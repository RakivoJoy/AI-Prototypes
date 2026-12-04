"""Check the nine-call pipeline without contacting a model."""

import copy
import json

import pytest

from src.generation import GenerationError
from src.primo import generate_primo


def test_generates_original_pairings_and_preserves_all_source_data(
    primo_document, fake_studio
):
    send, requests = fake_studio
    seed = {"news": copy.deepcopy(primo_document["batch"]["news"])}
    original = copy.deepcopy(seed)

    result = generate_primo(
        seed,
        model="fake",
        send=send,
        batch_id="synthetic-primo-v1",
        concept_reasoning="low",
        style_reasoning="medium",
        style_direction="experimental",
    )

    assert result == primo_document
    assert seed == original
    assert len(requests) == 9
    assert requests[0]["reasoning_effort"] == "low"
    for index, request in enumerate(requests[1:]):
        supplied = json.loads(request["messages"][1]["content"])
        concept = primo_document["batch"]["concepts"][index]
        assert supplied == {
            "concept": {k: v for k, v in concept.items() if k != "id"},
            "style_direction": "experimental",
            "previous_color_descriptions": [
                style["D"]["text"]
                for earlier in primo_document["batch"]["concepts"][:index]
                for style in primo_document["batch"]["styles"]
                if style["concept_id"] == earlier["id"]
            ],
        }
        assert request["reasoning_effort"] == "medium"
        assert request["model"] == "fake"


@pytest.mark.parametrize("seed", [{}, {"news": []}, {"news": "invalid"}])
def test_invalid_news_never_reaches_transport(seed):
    with pytest.raises(GenerationError):
        generate_primo(seed, model="fake", send=lambda _: pytest.fail("model called"))


def test_bad_style_stops_generation_without_returning_a_partial_batch(
    primo_document, fake_studio, scratch_path
):
    from functools import partial

    from src.artifacts import save_primo_checkpoint

    send, requests = fake_studio

    def broken(request):
        if len(requests) == 3:
            return {
                "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]
            }
        return send(request)

    with pytest.raises(GenerationError, match="concept 3.*Invalid styles output"):
        generate_primo(
            {"news": primo_document["batch"]["news"]},
            model="fake",
            send=broken,
            checkpoint=partial(save_primo_checkpoint, scratch_path),
        )
    assert len(requests) == 3
    assert {path.name for path in scratch_path.iterdir()} == {
        "concepts",
        "styles-01",
        "styles-02",
    }
    assert (
        len((scratch_path / "concepts" / "A.txt").read_text("utf-8").splitlines()) == 8
    )
    assert (
        len((scratch_path / "styles-02" / "D.txt").read_text("utf-8").splitlines()) == 2
    )


@pytest.mark.parametrize(
    "settings",
    [
        {"style_direction": "invalid"},
        {"concept_reasoning": ""},
        {"style_reasoning": ""},
    ],
)
def test_invalid_settings_fail_before_generation(primo_document, settings):
    with pytest.raises(GenerationError):
        generate_primo(
            {"news": primo_document["batch"]["news"]},
            model="fake",
            send=lambda _: pytest.fail("model called"),
            **settings,
        )
