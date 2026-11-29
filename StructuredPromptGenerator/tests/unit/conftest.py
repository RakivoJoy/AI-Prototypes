"""Shared synthetic data and fake LM Studio transport."""

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from src.generation import ROOT


@pytest.fixture
def scratch_path():
    # Give IDE and shell runs independent, writable temporary directories.
    with TemporaryDirectory(prefix="structured-prompt-test-") as directory:
        yield Path(directory)


@pytest.fixture
def primo_document():
    return json.loads((ROOT / "tests/fixtures/primo-v1.json").read_text("utf-8"))


@pytest.fixture
def fake_studio(primo_document):
    requests = []
    batch = primo_document["batch"]

    def send(request):
        requests.append(copy.deepcopy(request))
        seed = json.loads(request["messages"][1]["content"])
        if request["response_format"]["json_schema"]["name"] == "concepts":
            output = {
                "concepts": [
                    {key: value for key, value in concept.items() if key != "id"}
                    for concept in batch["concepts"]
                ]
            }
        else:
            [origin] = [
                c for c in batch["concepts"] if c["title"] == seed["concept"]["title"]
            ]
            output = {
                "styles": [
                    {
                        key: value
                        for key, value in style.items()
                        if key not in ("id", "concept_id")
                    }
                    for style in batch["styles"]
                    if style["concept_id"] == origin["id"]
                ]
            }
        return {
            "choices": [
                {"finish_reason": "stop", "message": {"content": json.dumps(output)}}
            ]
        }

    return send, requests
