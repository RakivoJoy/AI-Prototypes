"""Command-line entry point for Recombina Canvas generation."""

import argparse
import json
import os
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from src.artifacts import save_artifacts, save_primo_checkpoint
from src.generation import (
    PROMPTS,
    ROOT,
    GenerationError,
    JsonObject,
    ModelFailure,
    generate,
    validate_seed,
)
from src.lm_studio import load_model, loaded_model_ids, request_completion
from src.positive_news import is_news_digest, load_latest_news, load_news_digest
from src.primo import generate_primo
from src.settings import STYLE_DIRECTIONS, Settings, load_settings

ARTIFACTS_DIR = ROOT / "artifacts"
CONFIG_PATH = ROOT / "config.toml"
POSITIVE_NEWS_DIR = ROOT / "data" / "positive-news"


def _generate_with_fallback(
    args: argparse.Namespace,
    seed: JsonObject,
    calls: list[JsonObject],
    connection: dict[str, str | None],
    settings: Settings,
) -> tuple[JsonObject, str, JsonObject | None]:
    transport = partial(request_completion, monitor=args.task == "primo", **connection)
    send = partial(_record_completion, send=transport, calls=calls)
    task = "concepts" if args.task == "primo" else args.task
    reasoning = args.concept_reasoning if task == "concepts" else args.style_reasoning
    if not reasoning.strip() or (
        args.task == "primo" and not args.style_reasoning.strip()
    ):
        raise GenerationError("Reasoning effort must not be blank")
    if args.task == "primo":
        batch_id = str(uuid4())
        progress = ARTIFACTS_DIR / "primo-progress" / batch_id
        run = partial(
            generate_primo,
            seed,
            send=send,
            batch_id=batch_id,
            checkpoint=partial(save_primo_checkpoint, progress),
            concept_reasoning=args.concept_reasoning,
            style_reasoning=args.style_reasoning,
            style_direction=args.style_direction,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
        )
    else:
        run = partial(
            generate,
            task,
            seed,
            send=send,
            reasoning_effort=reasoning,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
        )
    models = loaded_model_ids(**connection)
    if args.model is not None:
        if args.model not in models:
            raise GenerationError(
                "Requested model is not loaded in LM Studio. Load it there first."
            )
        return run(model=args.model), args.model, None
    if len(models) > 1:
        raise GenerationError(
            "Multiple language models are loaded. "
            "Set lm_studio.model or pass --model with a loaded ID: " + ", ".join(models)
        )
    previous_model = models[0] if models else None
    if previous_model is not None:
        try:
            return run(model=previous_model), previous_model, None
        except ModelFailure as error:
            if args.task == "primo":
                raise GenerationError(
                    f"Generation with {previous_model} failed: {error}"
                ) from error
            print(f"Generation with {previous_model} failed: {error}", file=sys.stderr)
    else:
        # Check the input before requesting a model load for an empty server.
        validate_seed(task, seed)
    configured_model = settings.fallback_model
    if configured_model is None:
        raise GenerationError(f"Set lm_studio.fallback_model in {CONFIG_PATH}")
    print(
        f"Starting generation with fallback model {configured_model}", file=sys.stderr
    )
    model = (
        configured_model
        if configured_model in models
        else load_model(configured_model, **connection)
    )
    calls.clear()
    output = run(model=model)
    return (
        output,
        model,
        {"previous_model": previous_model, "configured_model": configured_model},
    )


def _record_completion(
    payload: JsonObject,
    *,
    send: Callable[[JsonObject], object],
    calls: list[JsonObject],
) -> object:
    started = perf_counter()
    response = send(payload)
    call = {
        "stage": payload["response_format"]["json_schema"]["name"],
        "requested_model": payload["model"],
        "elapsed_seconds": perf_counter() - started,
        "settings": {
            **{
                key: payload[key]
                for key in ("temperature", "max_tokens", "reasoning_effort", "stream")
            },
            "response_format": payload["response_format"]["type"],
        },
    }
    if isinstance(response, dict):
        if isinstance(response.get("model"), str):
            call["reported_model"] = response["model"]
        usage = response.get("usage")
        if isinstance(usage, dict):
            counts = {
                key: usage[key]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                if type(usage.get(key)) is int and usage[key] >= 0
            }
            if counts:
                call["usage"] = counts
    calls.append(call)
    return response


def _log_primo_failure(
    error: GenerationError, *, started: float, calls: list[JsonObject]
) -> None:
    path = ARTIFACTS_DIR / "primo-failures.jsonl"
    record = {
        "failed_at_utc": datetime.now(UTC).isoformat(),
        "elapsed_seconds": perf_counter() - started,
        "recorded_calls": len(calls),
        "error": str(error),
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")
    except OSError as log_error:
        print(f"Could not write Primo failure log: {log_error}", file=sys.stderr)


def main() -> int:
    """Generate JSON and automatic Primo exports, or export saved JSON offline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task",
        nargs="?",
        default="primo",
        choices=[*PROMPTS, "primo", "export"],
        help="Operation to run (default: primo)",
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        help="Input JSON. Primo uses config.toml or the latest news digest by default.",
    )
    parser.add_argument("--model", help="ID of an already loaded LM Studio model")
    parser.add_argument(
        "--concept-reasoning",
        help="LM Studio reasoning effort for concepts",
    )
    parser.add_argument(
        "--style-reasoning",
        help="LM Studio reasoning effort for styles",
    )
    parser.add_argument(
        "--style-direction",
        choices=STYLE_DIRECTIONS,
        help="Style preference for the full Primo workflow",
    )
    parser.add_argument(
        "--base-url",
        help="LM Studio server URL",
    )
    args = parser.parse_args()
    if args.input is None and args.task != "primo":
        parser.error(f"{args.task} requires an input file")

    try:
        if args.task != "export":
            settings = load_settings(CONFIG_PATH)
            args.model = settings.model if args.model is None else args.model
            if args.concept_reasoning is None:
                args.concept_reasoning = settings.concept_reasoning
            if args.style_reasoning is None:
                args.style_reasoning = settings.style_reasoning
            if args.style_direction is None:
                args.style_direction = settings.style_direction
            if args.base_url is None:
                args.base_url = os.environ.get("LM_STUDIO_BASE_URL", settings.base_url)
            if args.task == "primo" and args.input is None:
                args.input = settings.input_file
        if args.input is None:
            digest_path, seed = load_latest_news(POSITIVE_NEWS_DIR)
            print(f"Using the first four stories from {digest_path}", file=sys.stderr)
        elif args.task == "primo" and is_news_digest(args.input):
            seed = load_news_digest(args.input)
            print(f"Using the first four stories from {args.input}", file=sys.stderr)
        else:
            seed = json.loads(args.input.read_text(encoding="utf-8-sig"))
    except GenerationError as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, UnicodeError, json.JSONDecodeError):
        print(f"Could not read a UTF-8 JSON file at {args.input}", file=sys.stderr)
        return 1

    connection = {
        "base_url": args.base_url,
        "token": os.environ.get("LM_STUDIO_API_TOKEN"),
    }
    calls: list[JsonObject] = []
    try:
        metadata = None
        if args.task == "export":
            output = seed
        else:
            started_at = datetime.now(UTC)
            started = perf_counter()
            output, model, fallback = _generate_with_fallback(
                args, seed, calls, connection, settings
            )
            completion_tokens = [
                call["usage"]["completion_tokens"]
                for call in calls
                if "completion_tokens" in call.get("usage", {})
            ]
            metadata = {
                "version": 1,
                "task": args.task,
                "started_at_utc": started_at.isoformat(),
                "requested_model": model,
                "elapsed_seconds": perf_counter() - started,
                "completion_tokens": (
                    sum(completion_tokens)
                    if calls and len(completion_tokens) == len(calls)
                    else None
                ),
                "calls": calls,
            }
            if fallback is not None:
                metadata["fallback"] = fallback
            if args.task == "primo":
                output = {**output, "metadata": metadata}
        paths = save_artifacts(
            output, task=args.task, root=ARTIFACTS_DIR, metadata=metadata
        )
    except (GenerationError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        if args.task == "primo" and isinstance(error, GenerationError):
            _log_primo_failure(error, started=started, calls=calls)
        return 1
    # Keep stdout usable as JSON input to the next tool. Errors go to stderr.
    if args.task == "export":
        print(f"Exported from {args.input}", file=sys.stderr)
    for path in paths:
        print(f"Saved {path}", file=sys.stderr)
    if args.task != "export":
        # ASCII escapes keep redirected stdout portable across Windows code pages.
        print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
