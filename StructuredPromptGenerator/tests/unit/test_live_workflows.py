"""Exercise opt-in live test orchestration with fake completions and temp files."""

import json
import runpy
import shutil

import pytest

from src.generation import ROOT, GenerationError


@pytest.fixture
def evaluation_runner(scratch_path, monkeypatch, fake_studio):
    namespace = runpy.run_path(str(ROOT / "tests/integration/test_lm_studio.py"))
    run = namespace["test_primo_quality_against_standalone_styles_baseline"]
    for relative in (
        "tests/fixtures/concepts-input.json",
        "prompts/01-concepts.system.txt",
        "schemas/styles.schema.json",
    ):
        target = scratch_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    send, requests = fake_studio
    monkeypatch.setenv("LM_STUDIO_MODEL", "fake")
    monkeypatch.setenv("RECOMBINA_EVALUATE", "1")
    monkeypatch.setitem(run.__globals__, "ROOT", scratch_path)
    monkeypatch.setitem(
        run.__globals__, "request_completion", lambda request, **kw: send(request)
    )
    return run, requests


def test_quality_comparison_records_versions_settings_counts_and_baseline(
    evaluation_runner, scratch_path
):
    run, requests = evaluation_runner

    run()

    assert len(requests) == 17
    [saved] = (scratch_path / "artifacts").glob("*/*/*-evaluation.json")
    report = json.loads(saved.read_text("utf-8"))
    assert len(report["pipeline"]["primos"]) == 16
    assert len(report["baseline_styles"]) == 16
    assert report["structural_completion"] == {
        "pipeline": {"passed": 1, "attempted": 1},
        "baseline_style_calls": {"passed": 8, "attempted": 8},
    }
    assert len(report["fixture"]["sha256"]) == 64
    assert len(report["request_settings"]) == 17
    assert "token" not in report["request_settings"][0]
    assert report["pipeline_word_counts"]["C"]["total"] == 16
    assert report["baseline_word_counts"]["D"]["within_60_to_70"] == 0
    assert report["evaluation_version"] == 2
    assert report["human_review"]["painting_adherence"] is None
    assert report["human_review"]["palette_variety"] is None
    # Compare batch-aware generation with independent standalone calls.
    assert (
        len(
            json.loads(requests[8]["messages"][1]["content"])[
                "previous_color_descriptions"
            ]
        )
        == 14
    )
    assert all(
        "previous_color_descriptions" not in json.loads(r["messages"][1]["content"])
        for r in requests[9:]
    )
    assert report["human_review"]["boundary_adherence"] is None


def test_quality_comparison_retains_failure_evidence(
    evaluation_runner, scratch_path, monkeypatch
):
    run, _requests = evaluation_runner

    def fail(*args, **kwargs):
        raise GenerationError("simulated invalid response")

    monkeypatch.setitem(run.__globals__, "request_completion", fail)

    with pytest.raises(GenerationError):
        run()

    [saved] = (scratch_path / "artifacts").glob("*/*/*-evaluation.json")
    report = json.loads(saved.read_text("utf-8"))
    assert report["structural_completion"]["pipeline"] == {"passed": 0, "attempted": 1}
    assert report["error"] == "simulated invalid response"
    assert report["baseline_styles"] == []


def test_quality_comparison_requires_separate_opt_in(evaluation_runner, monkeypatch):
    run, requests = evaluation_runner
    monkeypatch.delenv("RECOMBINA_EVALUATE")

    with pytest.raises(pytest.skip.Exception):
        run()

    assert requests == []


def test_word_counts_use_separate_c_and_d_ranges():
    namespace = runpy.run_path(str(ROOT / "tests/integration/test_lm_studio.py"))
    counts = namespace["_word_counts"]
    styles = [
        {"C": {"text": "word " * c}, "D": {"text": "word " * d}}
        for c, d in [(39, 59), (40, 60), (50, 70), (51, 71)]
    ]

    result = counts(styles)

    assert result == {
        "C": {"counts": [39, 40, 50, 51], "within_40_to_50": 2, "total": 4},
        "D": {"counts": [59, 60, 70, 71], "within_60_to_70": 2, "total": 4},
    }
