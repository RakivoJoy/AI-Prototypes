"""Validate original concept/style pairings and assemble their prompts."""

from src.generation import JsonObject, GenerationError, _read_schema, _validate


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
