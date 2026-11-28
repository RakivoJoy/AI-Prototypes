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

from src.artifacts import save_artifacts
from src.generation import PROMPTS, ROOT, GenerationError, JsonObject, generate
from src.lm_studio import request_completion
from src.primo import generate_primo

ARTIFACTS_DIR = ROOT / "artifacts"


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


def main() -> int:
    """Generate JSON and automatic Primo exports, or export saved JSON offline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=[*PROMPTS, "primo", "export"])
    parser.add_argument(
        "input", type=Path, help="Seed JSON, or a saved Primo JSON for export"
    )
    parser.add_argument("--model", default=os.environ.get("LM_STUDIO_MODEL"))
    parser.add_argument(
        "--concept-reasoning",
        default="none",
        help="LM Studio reasoning effort for concepts",
    )
    parser.add_argument(
        "--style-reasoning",
        default="none",
        help="LM Studio reasoning effort for styles",
    )
    parser.add_argument(
        "--style-direction",
        default="balanced",
        choices=["balanced", "traditional", "experimental"],
        help="Style preference for the full Primo workflow",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
    )
    args = parser.parse_args()
    if args.task != "export" and not args.model:
        parser.error("provide --model or set LM_STUDIO_MODEL")

    # Accept the optional UTF-8 byte order mark emitted by some Windows editors.
    try:
        seed = json.loads(args.input.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print(f"Could not read a UTF-8 JSON file at {args.input}", file=sys.stderr)
        return 1

    # Bind connection settings here so generation can accept a fake transport in tests.
    transport = partial(
        request_completion,
        base_url=args.base_url,
        token=os.environ.get("LM_STUDIO_API_TOKEN"),
    )
    calls: list[JsonObject] = []
    send = partial(_record_completion, send=transport, calls=calls)
    try:
        metadata = None
        if args.task != "export":
            started_at = datetime.now(UTC)
            started = perf_counter()
        if args.task == "export":
            output = seed
        elif args.task == "primo":
            output = generate_primo(
                seed,
                model=args.model,
                send=send,
                concept_reasoning=args.concept_reasoning,
                style_reasoning=args.style_reasoning,
                style_direction=args.style_direction,
            )
        else:
            reasoning = (
                args.concept_reasoning
                if args.task == "concepts"
                else args.style_reasoning
            )
            output = generate(
                args.task, seed, model=args.model, send=send, reasoning_effort=reasoning
            )
        if args.task != "export":
            completion_tokens = [
                call["usage"]["completion_tokens"]
                for call in calls
                if "completion_tokens" in call.get("usage", {})
            ]
            metadata = {
                "version": 1,
                "task": args.task,
                "started_at_utc": started_at.isoformat(),
                "requested_model": args.model,
                "elapsed_seconds": perf_counter() - started,
                "completion_tokens": (
                    sum(completion_tokens)
                    if calls and len(completion_tokens) == len(calls)
                    else None
                ),
                "calls": calls,
            }
            if args.task == "primo":
                output = {**output, "metadata": metadata}
        paths = save_artifacts(
            output, task=args.task, root=ARTIFACTS_DIR, metadata=metadata
        )
    except (GenerationError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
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
