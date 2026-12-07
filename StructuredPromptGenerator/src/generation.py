"""Prepare Recombina Canvas requests and validate their results."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, ValidationError

JsonObject = dict[str, Any]
# Resolve assets relative to the source file so callers can run from any directory.
ROOT = Path(__file__).resolve().parents[1]
PROMPTS = {"concepts": "01-concepts.system.txt", "styles": "02-styles.system.txt"}
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 4096


class GenerationError(ValueError):
    """A generation input or response did not meet its contract."""


class ModelFailure(GenerationError):
    """A completion request failed or returned unusable output."""


def _read_schema(name: str) -> JsonObject:
    return json.loads(
        (ROOT / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8")
    )


def _validate(
    value: object, schema: JsonObject, label: str, *, check_formats: bool = False
) -> None:
    format_checker = Draft202012Validator.FORMAT_CHECKER if check_formats else None
    try:
        Draft202012Validator(schema, format_checker=format_checker).validate(value)
    except ValidationError as error:
        # Report the failing path and rule without echoing private inputs or output.
        raise GenerationError(
            f"Invalid {label} at {error.json_path} ({error.validator})"
        ) from None


def validate_seed(task: str, seed: JsonObject) -> JsonObject:
    """Validate the stage's seed and return its response schema."""
    if task not in PROMPTS:
        raise GenerationError(f"Unknown generation task: {task}")

    # Reuse the existing data contracts for the news list and the originating concept.
    concept_schema = _read_schema("concepts")
    if task == "concepts":
        properties = {"news": _read_schema("batch")["properties"]["news"]}
        required = ["news"]
        output_schema = concept_schema
    else:
        properties = {
            "concept": concept_schema["properties"]["concepts"]["items"],
            "style_direction": {"enum": ["balanced", "traditional", "experimental"]},
            "previous_color_descriptions": {
                "type": "array",
                "items": {"type": "string", "pattern": r"\S"},
                "maxItems": 14,
            },
        }
        required = ["concept"]
        output_schema = _read_schema(task)
    _validate(
        seed,
        {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
        f"{task} input",
    )

    if task == "concepts":
        news_ids = {story["id"] for story in seed["news"]}
        if len(news_ids) != len(seed["news"]):
            raise GenerationError("Invalid concepts input: news IDs must be distinct")
    return output_schema


def generate(
    task: str,
    seed: JsonObject,
    *,
    model: str,
    send: Callable[[JsonObject], object],
    reasoning_effort: str = "none",
    temperature: float = DEFAULT_TEMPERATURE,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> JsonObject:
    """Run one concepts or styles call using the supplied completion transport."""
    if not reasoning_effort.strip():
        raise GenerationError("Reasoning effort must not be blank")
    output_schema = validate_seed(task, seed)

    system_prompt = (ROOT / "prompts" / PROMPTS[task]).read_text(encoding="utf-8")
    response = send(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(seed, ensure_ascii=False)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": task, "strict": True, "schema": output_schema},
            },
            "stream": False,
            # Leave the completion budget available for the JSON response.
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    )
    try:
        choice = response["choices"][0]
        finish_reason = choice["finish_reason"]
        content = choice["message"]["content"]
    except (TypeError, KeyError, IndexError):
        raise ModelFailure("Malformed LM Studio completion response") from None
    if finish_reason != "stop":
        raise ModelFailure(
            f"LM Studio completion did not finish normally ({finish_reason})"
        )
    try:
        output = json.loads(content)
    except (TypeError, json.JSONDecodeError):
        raise ModelFailure("LM Studio completion content is not valid JSON") from None

    # Validate locally even when the server receives a response schema.
    try:
        _validate(output, output_schema, f"{task} output")
    except GenerationError as error:
        raise ModelFailure(str(error)) from None
    # News references must also match this request's IDs.
    if task == "concepts":
        news_ids = {story["id"] for story in seed["news"]}
        if any(
            not news_ids.issuperset(concept["news_ids"])
            for concept in output["concepts"]
        ):
            raise ModelFailure("Concepts output refers to an unknown news ID")
    return output
