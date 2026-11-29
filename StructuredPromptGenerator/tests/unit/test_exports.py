"""Verify line-oriented element exports preserve original pairings."""

import copy

import pytest

from src.exports import element_texts
from src.generation import GenerationError
from src.primo import assemble_prompt


def test_export_counts_and_every_candidate_mapping(primo_document):
    original = copy.deepcopy(primo_document)

    texts = element_texts(primo_document)

    assert set(texts) == set("ABCD")
    lines = {letter: content.splitlines() for letter, content in texts.items()}
    assert {k: len(v) for k, v in lines.items()} == {"A": 8, "B": 8, "C": 16, "D": 16}
    for index, candidate in enumerate(primo_document["primos"]):
        assert (
            " ".join(
                [
                    lines["A"][index % 8],
                    lines["B"][index % 8],
                    lines["C"][index],
                    lines["D"][index],
                ]
            )
            == candidate["prompt"]
        )
    assert all(
        content.endswith("\n") and "\n\n" not in content for content in texts.values()
    )
    assert primo_document == original


@pytest.mark.parametrize("separator", ["\n", "\r\n", "\r", "\u2028", "\v"])
def test_embedded_line_breaks_only_change_exported_text(primo_document, separator):
    batch = primo_document["batch"]
    batch["concepts"][0]["A"]["text"] = f"Ångström{separator}水"
    for index in (0, 8):
        primo_document["primos"][index]["prompt"] = assemble_prompt(
            batch["concepts"][0], batch["styles"][index]
        )

    texts = element_texts(primo_document)

    assert texts["A"].splitlines()[0] == "Ångström 水"
    assert batch["concepts"][0]["A"]["text"] == f"Ångström{separator}水"


def test_identical_text_from_distinct_sources_is_not_deduplicated(primo_document):
    batch = primo_document["batch"]
    batch["concepts"][1]["A"]["text"] = batch["concepts"][0]["A"]["text"]
    for index in (1, 9):
        primo_document["primos"][index]["prompt"] = assemble_prompt(
            batch["concepts"][1], batch["styles"][index]
        )

    lines = element_texts(primo_document)["A"].splitlines()

    assert len(lines) == 8
    assert lines[0] == lines[1]


def test_commas_are_replaced_only_in_all_four_exports(primo_document):
    batch = primo_document["batch"]
    for sources, letters in ((batch["concepts"], "AB"), (batch["styles"], "CD")):
        for source in sources:
            for letter in letters:
                source[letter]["text"] = f"{letter}: red, blue,\ngreen."
    for index, candidate in enumerate(primo_document["primos"]):
        candidate["prompt"] = assemble_prompt(
            batch["concepts"][index % 8], batch["styles"][index]
        )
    original = copy.deepcopy(primo_document)

    texts = element_texts(primo_document)

    for letter, count in (("A", 8), ("B", 8), ("C", 16), ("D", 16)):
        assert texts[letter] == f"{letter}: red; blue; green.\n" * count
        assert "," not in texts[letter]
    assert primo_document == original


def test_export_rejects_bad_input_before_producing_text(primo_document):
    del primo_document["batch"]["styles"][0]["D"]

    with pytest.raises(GenerationError):
        element_texts(primo_document)
