"""Check generation contracts with fake completions and no running model."""

import json

import pytest

from src.generation import GenerationError, generate


def news_input():
    return {
        "news": [
            {
                "id": f"n{i}",
                "headline": "Test headline",
                "summary": "Test summary",
                "url": f"https://example.com/{i}",
            }
            for i in range(4)
        ]
    }


def concept_output():
    # Use structurally valid fragments. Creative quality is evaluated separately.
    element = {
        "text": "A short test fragment.",
        "tags": ["organic", "sparse"],
        "avoid_tags": [],
    }
    return {
        "concepts": [
            {
                "title": f"Concept {i}",
                "idea": "A test idea",
                "news_ids": ["n0"],
                "news_connection": "symbolic",
                "themes": ["growth", "community"],
                "A": element,
                "B": element,
            }
            for i in range(8)
        ]
    }


def completion(content, finish_reason="stop"):
    return {
        "choices": [{"finish_reason": finish_reason, "message": {"content": content}}]
    }


def test_concepts_sends_seed_and_schema_and_returns_decoded_output():
    requests = []
    seed = news_input()
    output = concept_output()

    # Capture the request so assertions can inspect the system prompt and payload.
    def fake_request(request):
        requests.append(request)
        return completion(json.dumps(output))

    result = generate("concepts", seed, model="test-model", send=fake_request)

    assert result == output
    [request] = requests
    assert request["model"] == "test-model"
    assert request["reasoning_effort"] == "none"
    system, user = request["messages"]
    assert system["role"] == "system"
    assert "exactly eight distinct concepts" in system["content"]
    assert user["role"] == "user"
    assert json.loads(user["content"]) == seed
    schema = request["response_format"]["json_schema"]["schema"]
    assert schema["properties"]["concepts"]["minItems"] == 8


@pytest.mark.parametrize("seed", [{}, {"news": []}])
def test_missing_news_fails_before_calling_model(seed):
    def unexpected_request(_):
        pytest.fail("Invalid seed must not reach LM Studio")

    with pytest.raises(GenerationError, match="Invalid concepts input"):
        generate("concepts", seed, model="test-model", send=unexpected_request)


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        (completion("{"), "valid JSON"),
        (completion('{"concepts": []}'), "Invalid concepts output"),
        (completion("{}", "length"), "length"),
        ({"choices": []}, "completion"),
    ],
)
def test_rejects_invalid_completions(reply, message):
    with pytest.raises(GenerationError, match=message):
        generate("concepts", news_input(), model="test-model", send=lambda _: reply)


def test_rejects_unknown_news_id():
    output = concept_output()
    output["concepts"][0]["news_ids"] = ["invented"]

    with pytest.raises(GenerationError, match="unknown news ID"):
        generate(
            "concepts",
            news_input(),
            model="test-model",
            send=lambda _: completion(json.dumps(output)),
        )


@pytest.mark.parametrize("previous", [None, [], ["Violet shadows with amber accents."]])
def test_styles_passes_through_originating_concept_and_direction(previous):
    seed = {
        "concept": concept_output()["concepts"][0],
        "style_direction": "experimental",
    }
    if previous is not None:
        seed["previous_color_descriptions"] = previous
    element = {
        "text": "A test fragment.",
        "tags": ["graphic", "restrained"],
        "avoid_tags": [],
    }
    output = {
        "styles": [
            {
                "name": medium,
                "medium": medium,
                "medium_family": medium,
                "tags": ["test", "example"],
                "C": element,
                "D": element,
            }
            for medium in ("ink", "collage")
        ]
    }

    def fake_request(request):
        assert "exactly two genuinely different" in request["messages"][0]["content"]
        assert json.loads(request["messages"][1]["content"]) == seed
        assert request["response_format"]["json_schema"]["name"] == "styles"
        return completion(json.dumps(output))

    assert generate("styles", seed, model="test-model", send=fake_request) == output


@pytest.mark.parametrize("previous", ["red", [42], [""], ["  "], ["blue"] * 15])
def test_invalid_color_history_fails_before_calling_model(previous):
    seed = {
        "concept": concept_output()["concepts"][0],
        "previous_color_descriptions": previous,
    }

    with pytest.raises(GenerationError, match="Invalid styles input"):
        generate(
            "styles", seed, model="fake", send=lambda _: pytest.fail("model called")
        )
