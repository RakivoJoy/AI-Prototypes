"""Exercise the complete Primo contract with distinct, synthetic DNA."""

import copy
import json

import pytest

from src.generation import ROOT, GenerationError
from src.primo import validate_primo


@pytest.fixture
def primo_document():
    return json.loads((ROOT / "tests/fixtures/primo-v1.json").read_text("utf-8"))


def test_complete_fixture_is_valid_and_keeps_both_original_pairings(primo_document):
    original = copy.deepcopy(primo_document)

    validate_primo(primo_document)

    assert primo_document == original
    batch = primo_document["batch"]
    for index, candidate in enumerate(primo_document["primos"]):
        concept = batch["concepts"][index % 8]
        style = batch["styles"][index]
        assert candidate["concept_id"] == concept["id"] == style["concept_id"]
        assert candidate["style_id"] == style["id"]
        assert candidate["prompt"] == " ".join(
            [
                concept["A"]["text"],
                concept["B"]["text"],
                style["C"]["text"],
                style["D"]["text"],
            ]
        )


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "count",
        "duplicate_concept",
        "duplicate_style",
        "duplicate_news",
        "unknown_news",
        "unknown_concept",
        "crossover",
        "prompt",
        "order",
        "draft",
        "duplicate_primo",
        "unknown_style",
        "blank_element",
    ],
)
def test_rejects_incomplete_or_inconsistent_primos(primo_document, change):
    batch = primo_document["batch"]
    if change == "missing":
        del batch["styles"][0]["C"]
    elif change == "count":
        batch["styles"].pop()
    elif change.startswith("duplicate_"):
        collection = {
            "concept": batch["concepts"],
            "style": batch["styles"],
            "news": batch["news"],
            "primo": primo_document["primos"],
        }[change.removeprefix("duplicate_")]
        collection[1]["id"] = collection[0]["id"]
    elif change == "unknown_news":
        batch["concepts"][0]["news_ids"] = ["missing"]
    elif change == "unknown_concept":
        batch["styles"][0]["concept_id"] = "missing"
    elif change == "crossover":
        primo_document["primos"][0]["style_id"] = batch["styles"][1]["id"]
    elif change == "unknown_style":
        primo_document["primos"][0]["style_id"] = "missing"
    elif change == "prompt":
        primo_document["primos"][0]["prompt"] += " Rewrite."
    elif change == "order":
        batch["styles"][0], batch["styles"][1] = batch["styles"][1], batch["styles"][0]
    elif change == "draft":
        batch["status"] = "draft"
    else:
        batch["concepts"][0]["A"]["text"] = "\n "

    with pytest.raises(GenerationError):
        validate_primo(primo_document)
