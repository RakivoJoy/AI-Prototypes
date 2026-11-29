"""Verify that model discovery reads loaded instances without loading models."""

import io
import json

import pytest

from src import lm_studio
from src.generation import GenerationError


def test_discovery_reads_only_loaded_language_model_instances(monkeypatch):
    response = {
        "models": [
            {"type": "llm", "key": "qwen", "loaded_instances": []},
            {"type": "llm", "key": "gemma", "loaded_instances": [{"id": "my-gemma"}]},
            {"type": "embedding", "loaded_instances": [{"id": "embedding-model"}]},
        ]
    }

    def open_models(request, *, timeout):
        assert request.get_method() == "GET"
        assert request.full_url == "http://localhost:4321/proxy/api/v1/models"
        assert request.get_header("Authorization") == "Bearer test-token"
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(lm_studio, "urlopen", open_models)

    assert lm_studio.loaded_model_ids(
        base_url="http://localhost:4321/proxy/v1/", token="test-token"
    ) == ["my-gemma"]


def test_discovery_rejects_a_response_without_loaded_instance_data(monkeypatch):
    monkeypatch.setattr(
        lm_studio,
        "urlopen",
        lambda *a, **kw: io.BytesIO(b'{"models":[{"type":"llm"}]}'),
    )
    with pytest.raises(GenerationError, match="Invalid LM Studio model list"):
        lm_studio.loaded_model_ids(base_url="http://localhost:1234/v1")


def test_load_uses_native_api_and_returns_the_instance_id(monkeypatch):
    def open_load(request, *, timeout):
        assert request.get_method() == "POST"
        assert request.full_url == "http://localhost:1234/api/v1/models/load"
        assert request.get_header("Authorization") == "Bearer test-token"
        assert json.loads(request.data) == {"model": "configured-model"}
        return io.BytesIO(b'{"type":"llm","status":"loaded","instance_id":"instance"}')

    monkeypatch.setattr(lm_studio, "urlopen", open_load)
    assert (
        lm_studio.load_model(
            "configured-model", base_url="http://localhost:1234/v1", token="test-token"
        )
        == "instance"
    )
