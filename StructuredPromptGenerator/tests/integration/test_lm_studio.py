"""Opt-in complete Primo smoke test and standalone styles comparison."""

import json
import os
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256

import pytest

from src.artifacts import save_artifacts
from src.exports import element_texts
from src.generation import ROOT, GenerationError, generate
from src.lm_studio import request_completion
from src.primo import generate_primo

pytestmark = pytest.mark.lm_studio


def test_complete_primo_against_live_model():
    # Require an explicit model even when someone collects the entire tests tree.
    model = os.environ.get("LM_STUDIO_MODEL")
    if not model:
        pytest.skip("Set LM_STUDIO_MODEL to opt into live LM Studio calls")
    send = partial(
        request_completion,
        base_url=os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
        token=os.environ.get("LM_STUDIO_API_TOKEN"),
    )
    fixture = ROOT / "tests/fixtures/concepts-input.json"
    seed = json.loads(fixture.read_text(encoding="utf-8"))

    document = generate_primo(seed, model=model, send=send)
    paths = save_artifacts(document, task="primo", root=ROOT / "artifacts")

    assert len(document["primos"]) == 16
    assert len(paths) == 5
    assert [len(text.splitlines()) for text in element_texts(document).values()] == [
        8,
        8,
        16,
        16,
    ]


def _word_counts(styles):
    """Whitespace-separated word counts; semantic boundaries need human review."""
    return {
        letter: {
            "counts": [len(style[letter]["text"].split()) for style in styles],
            "within_40_to_50": sum(
                40 <= len(style[letter]["text"].split()) <= 50 for style in styles
            ),
            "total": len(styles),
        }
        for letter in "CD"
    }


def test_primo_quality_against_standalone_styles_baseline():
    # This adds up to 17 calls; require a separate, deliberate opt-in.
    model = os.environ.get("LM_STUDIO_MODEL")
    if not model or os.environ.get("RECOMBINA_EVALUATE") != "1":
        pytest.skip(
            "Set LM_STUDIO_MODEL and RECOMBINA_EVALUATE=1 for quality comparison"
        )
    requests = []

    def send(payload):
        requests.append(
            {
                key: payload[key]
                for key in ("model", "reasoning_effort", "temperature", "max_tokens")
            }
        )
        return request_completion(
            payload,
            base_url=os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
            token=os.environ.get("LM_STUDIO_API_TOKEN"),
        )

    fixture = ROOT / "tests/fixtures/concepts-input.json"
    seed = json.loads(fixture.read_text("utf-8"))
    report = {
        "evaluation_version": 1,
        "fixture": {
            "path": "tests/fixtures/concepts-input.json",
            "sha256": sha256(fixture.read_bytes()).hexdigest(),
        },
        "model": model,
        "server_model_configuration": os.environ.get(
            "LM_STUDIO_MODEL_CONFIGURATION",
            "Not supplied; record model file/quantization and server load settings manually",
        ),
        "asset_sha256": {
            str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
            for folder in ("prompts", "schemas")
            for path in sorted((ROOT / folder).glob("*"))
            if path.is_file()
        },
        "request_settings": requests,
        "structural_completion": {
            "pipeline": {"passed": 0, "attempted": 1},
            "baseline_style_calls": {"passed": 0, "attempted": 0},
        },
        "human_review": {
            "boundary_adherence": None,
            "style_differentiation": None,
            "concept_compatibility": None,
        },
    }
    baseline = []
    try:
        document = generate_primo(seed, model=model, send=send)
        report["pipeline"] = document
        report["structural_completion"]["pipeline"]["passed"] = 1
        report["pipeline_word_counts"] = _word_counts(document["batch"]["styles"])
        # Reuse the exact originating concepts so this isolates style generation.
        for stored in document["batch"]["concepts"]:
            concept = {key: value for key, value in stored.items() if key != "id"}
            report["structural_completion"]["baseline_style_calls"]["attempted"] += 1
            output = generate(
                "styles",
                {"concept": concept, "style_direction": "balanced"},
                model=model,
                send=send,
            )
            baseline.extend(
                {"concept_id": stored["id"], **style} for style in output["styles"]
            )
            report["structural_completion"]["baseline_style_calls"]["passed"] += 1
        report["baseline_word_counts"] = _word_counts(baseline)
    except GenerationError as error:
        report["error"] = str(error)
        raise
    finally:
        report["baseline_styles"] = baseline
        # Retain partial/failure evidence too, exclusively in ignored artifacts.
        moment = datetime.now(UTC)
        folder = ROOT / "artifacts" / moment.strftime("%Y-%m-%d-%H")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"evaluation-{moment.strftime('%Y%m%dT%H%M%S%fZ')}.json"
        with path.open("x", encoding="utf-8", newline="\n") as target:
            json.dump(report, target, indent=2, ensure_ascii=False)
            target.write("\n")
        print(f"Evaluation evidence: {path}")
