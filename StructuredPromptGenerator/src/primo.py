"""Validate original concept/style pairings and assemble their prompts."""

from collections.abc import Callable
from copy import deepcopy
from uuid import uuid4

from src.generation import (
    DEFAULT_MAX_TOKENS,
    DEFAULT_TEMPERATURE,
    GenerationError,
    JsonObject,
    _read_schema,
    _validate,
    generate,
)


def generate_primo(
    seed: JsonObject,
    *,
    model: str,
    send: Callable[[JsonObject], object],
    batch_id: str | None = None,
    concept_reasoning: str = "none",
    style_reasoning: str = "none",
    style_direction: str = "balanced",
    temperature: float = DEFAULT_TEMPERATURE,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    checkpoint: Callable[[int, list[JsonObject]], None] | None = None,
) -> JsonObject:
    """Generate eight concepts and two original styles each in nine calls.

    Each stage validates locally. Failures stop the batch; callers only receive
    complete, validated documents. IDs for concepts/styles are local to a batch.
    The optional checkpoint receives validated concepts at index zero and each
    validated style pair at its one-based concept index.
    """
    if style_direction not in ("balanced", "traditional", "experimental"):
        raise GenerationError("Invalid style direction")
    if not concept_reasoning.strip() or not style_reasoning.strip():
        raise GenerationError("Reasoning effort must not be blank")
    concepts = generate(
        "concepts",
        seed,
        model=model,
        send=send,
        reasoning_effort=concept_reasoning,
        temperature=temperature,
        max_tokens=max_tokens,
    )["concepts"]
    if checkpoint is not None:
        checkpoint(0, concepts)
    stored_concepts = []
    style_pairs = []
    previous_color_descriptions = []
    for index, concept in enumerate(concepts, 1):
        concept_id = f"concept-{index}"
        stored_concepts.append({"id": concept_id, **concept})
        try:
            styles = generate(
                "styles",
                {
                    "concept": concept,
                    "style_direction": style_direction,
                    "previous_color_descriptions": previous_color_descriptions.copy(),
                },
                model=model,
                send=send,
                reasoning_effort=style_reasoning,
                temperature=temperature,
                max_tokens=max_tokens,
            )["styles"]
        except GenerationError as error:
            raise type(error)(f"Styles for concept {index} failed: {error}") from None
        if checkpoint is not None:
            checkpoint(index, styles)
        # Share only color/light context, without importing earlier subjects or media.
        previous_color_descriptions.extend(style["D"]["text"] for style in styles)
        style_pairs.append(
            [
                {"id": f"style-{index}-{slot}", "concept_id": concept_id, **style}
                for slot, style in enumerate(styles, 1)
            ]
        )
    styles = [pair[slot] for slot in range(2) for pair in style_pairs]
    document = {
        "batch": {
            "schema_version": "0.2",
            "batch_id": batch_id if batch_id is not None else str(uuid4()),
            "status": "ready",
            "news": deepcopy(seed["news"]),
            "concepts": stored_concepts,
            "styles": styles,
        },
        "primos": [
            {
                "id": f"primo-{index + 1}",
                "concept_id": style["concept_id"],
                "style_id": style["id"],
                "prompt": assemble_prompt(stored_concepts[index % 8], style),
            }
            for index, style in enumerate(styles)
        ],
    }
    validate_primo(document)
    return document


def assemble_prompt(concept: JsonObject, style: JsonObject) -> str:
    """Join the original A/B/C/D text with spaces, without rewriting it."""
    return " ".join(
        [
            concept["A"]["text"],
            concept["B"]["text"],
            style["C"]["text"],
            style["D"]["text"],
        ]
    )


def validate_primo(document: object) -> None:
    """Require a complete, ordered batch and sixteen unchanged original pairings.

    The first eight styles/primos follow concept order; the second eight repeat
    that order with each concept's second original style. DNA lives in the batch,
    while Primo records reference those sources and retain the assembled prompt.
    """
    schema = _read_schema("primo")
    # Resolve the single local reference explicitly: never fetch schemas online.
    schema["properties"]["batch"] = _read_schema("batch")
    _validate(document, schema, "Primo document")
    batch = document["batch"]
    concepts, styles = batch["concepts"], batch["styles"]
    if batch["status"] != "ready" or len(concepts) != 8 or len(styles) != 16:
        raise GenerationError(
            "Primo requires a ready batch with 8 concepts and 16 styles"
        )
    for collection in (batch["news"], concepts, styles, document["primos"]):
        if len({item["id"] for item in collection}) != len(collection):
            raise GenerationError("Primo IDs must be distinct within each collection")
    news_ids = {story["id"] for story in batch["news"]}
    for concept in concepts:
        if not news_ids.issuperset(concept["news_ids"]):
            raise GenerationError("Primo concept refers to an unknown news ID")
    for index, (style, candidate) in enumerate(zip(styles, document["primos"])):
        concept = concepts[index % 8]
        if (
            style["concept_id"] != concept["id"]
            or candidate["concept_id"] != concept["id"]
            or candidate["style_id"] != style["id"]
        ):
            raise GenerationError("Primo pairing or group order is invalid")
        for source, letters in ((concept, "AB"), (style, "CD")):
            if any(not source[letter]["text"].strip() for letter in letters):
                raise GenerationError("Primo element text must not be blank")
        if candidate["prompt"] != assemble_prompt(concept, style):
            raise GenerationError("Primo prompt does not match its original DNA")
