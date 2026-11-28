"""Smoke test the two Recombina calls against a running LM Studio server."""

import json
import os
from functools import partial
from pathlib import Path

import pytest

from src.generation import generate
from src.lm_studio import request_completion

pytestmark = pytest.mark.lm_studio


def test_recombina_concepts_then_styles_against_live_model():
    # Require an explicit model even when someone collects the entire tests tree.
    model = os.environ.get("LM_STUDIO_MODEL")
    if not model:
        pytest.skip("Set LM_STUDIO_MODEL to opt into live LM Studio calls")
    send = partial(
        request_completion,
        base_url=os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
        token=os.environ.get("LM_STUDIO_API_TOKEN"),
    )
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "concepts-input.json"
    seed = json.loads(fixture.read_text(encoding="utf-8"))

    # Feed a generated concept into styles to exercise the real handoff.
    concepts = generate("concepts", seed, model=model, send=send)["concepts"]
    styles = generate("styles", {"concept": concepts[0]}, model=model, send=send)[
        "styles"
    ]

    assert len(concepts) == 8
    assert len(styles) == 2
