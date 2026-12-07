"""Check that the command saves validated output without contacting LM Studio."""

import json
import re
import shlex
import sys
import xml.etree.ElementTree as ET

import pytest

from src import cli
from src.generation import ROOT, GenerationError
from src.primo import assemble_prompt


@pytest.fixture(autouse=True)
def isolate_cli_settings(scratch_path, monkeypatch):
    config = scratch_path / "config.toml"
    config.write_text("", encoding="utf-8")
    monkeypatch.setattr(cli, "CONFIG_PATH", config)
    monkeypatch.delenv("LM_STUDIO_BASE_URL", raising=False)


@pytest.fixture
def loaded_fake_model(monkeypatch):
    monkeypatch.setattr(cli, "loaded_model_ids", lambda **kwargs: ["other", "fake"])


@pytest.mark.usefixtures("loaded_fake_model")
def test_cli_saves_timestamped_json(scratch_path, monkeypatch, capsys):
    seed = scratch_path / "seed.json"
    seed.write_text("{}", encoding="utf-8")
    output = {"concepts": [{"title": "Example"}]}
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(cli, "generate", lambda *args, **kwargs: output)
    monkeypatch.setattr(
        sys, "argv", ["generator", "concepts", str(seed), "--model", "fake"]
    )

    assert cli.main() == 0

    [saved] = (scratch_path / "artifacts").glob("*/*/*-concepts.json")
    assert re.fullmatch(r"\d{8}T\d{6}-concepts\.json", saved.name)
    assert saved.with_name(saved.name.replace("-concepts", "-metadata")).is_file()
    assert json.loads(saved.read_text(encoding="utf-8")) == output
    captured = capsys.readouterr()
    assert json.loads(captured.out) == output
    assert str(saved) in captured.err


@pytest.mark.usefixtures("loaded_fake_model")
def test_primo_command_saves_complete_json_and_automatic_exports(
    scratch_path, monkeypatch, capsys, primo_document, fake_studio
):
    send, requests = fake_studio
    seed = scratch_path / "seed.json"
    seed.write_text(
        json.dumps({"news": primo_document["batch"]["news"]}), encoding="utf-8"
    )
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    ticks = iter([0, *range(1, 19), 20])
    monkeypatch.setattr(cli, "perf_counter", lambda: next(ticks))

    def complete(payload, **kwargs):
        return {
            **send(payload),
            "model": "served-model",
            "usage": {"prompt_tokens": 40, "completion_tokens": 20, "extra": "ignore"},
        }

    monkeypatch.setattr(cli, "request_completion", complete)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "generator",
            "primo",
            str(seed),
            "--model",
            "fake",
            "--concept-reasoning",
            "low",
            "--style-reasoning",
            "medium",
        ],
    )

    assert cli.main() == 0

    [saved] = (scratch_path / "artifacts").glob("*/*/*-primo.json")
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{2}", saved.parent.parent.name)
    timestamp = saved.stem.removesuffix("-primo")
    assert re.fullmatch(r"\d{8}T\d{6}", timestamp)
    assert saved.parent.name == timestamp
    metadata = json.loads(
        saved.with_name(f"{timestamp}-metadata.json").read_text("utf-8")
    )
    assert metadata["task"] == "primo"
    assert metadata["elapsed_seconds"] == 20
    assert metadata["completion_tokens"] == 180
    payload_files = {
        path.name: path.read_bytes()
        for path in saved.parent.iterdir()
        if not path.name.endswith("-metadata.json")
    }
    assert set(metadata["output_files"]) == set(payload_files)
    for name, data in payload_files.items():
        assert metadata["output_files"][name] == {
            "bytes": len(data),
            "estimated_tokens": (len(data) + 3) // 4,
        }
    assert [call["stage"] for call in metadata["calls"]] == ["concepts"] + [
        "styles"
    ] * 8
    for call, request in zip(metadata["calls"], requests, strict=True):
        assert call["elapsed_seconds"] == 1
        assert call["requested_model"] == "fake"
        assert call["reported_model"] == "served-model"
        assert call["usage"] == {"prompt_tokens": 40, "completion_tokens": 20}
        assert call["settings"] == {
            "temperature": request["temperature"],
            "max_tokens": request["max_tokens"],
            "reasoning_effort": request["reasoning_effort"],
            "stream": request["stream"],
            "response_format": "json_schema",
        }
    output = json.loads(saved.read_text("utf-8"))
    assert output["metadata"] == {
        key: value for key, value in metadata.items() if key != "output_files"
    }
    assert json.loads(capsys.readouterr().out) == output
    assert len(requests) == 9
    assert requests[0]["reasoning_effort"] == "low"
    assert all(r["reasoning_effort"] == "medium" for r in requests[1:])
    lines = {}
    for letter, count in zip("ABCD", (8, 8, 16, 16)):
        path = saved.parent / f"{letter}.txt"
        raw = path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf")
        assert raw.endswith(b"\n") and b"\r" not in raw
        lines[letter] = raw.decode("utf-8").splitlines()
        assert len(lines[letter]) == count
    for index, candidate in enumerate(output["primos"]):
        assert candidate["prompt"] == " ".join(
            [
                lines["A"][index % 8],
                lines["B"][index % 8],
                lines["C"][index],
                lines["D"][index],
            ]
        )


@pytest.mark.parametrize("with_metadata", [False, True])
def test_offline_export_needs_no_model_and_preserves_source(
    scratch_path, monkeypatch, capsys, primo_document, with_metadata
):
    monkeypatch.setattr(cli, "CONFIG_PATH", scratch_path / "missing-config.toml")
    if with_metadata:
        primo_document["metadata"] = {"version": 1, "requested_model": "fake"}
    batch = primo_document["batch"]
    batch["concepts"][0]["A"]["text"] = "Ångström 水"
    for index in (0, 8):
        primo_document["primos"][index]["prompt"] = assemble_prompt(
            batch["concepts"][0], batch["styles"][index]
        )
    source = scratch_path / "existing.json"
    source.write_text(json.dumps(primo_document), encoding="utf-8")
    original = source.read_bytes()
    monkeypatch.delenv("LM_STUDIO_MODEL", raising=False)
    monkeypatch.setattr(
        cli, "loaded_model_ids", lambda **kwargs: pytest.fail("model discovery called")
    )
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(
        cli, "request_completion", lambda *a, **kw: pytest.fail("model called")
    )
    monkeypatch.setattr(sys, "argv", ["generator", "export", str(source)])

    assert cli.main() == 0
    assert cli.main() == 0

    assert source.read_bytes() == original
    assert len(list((scratch_path / "artifacts").glob("*/*/*.txt"))) == 8
    assert not list((scratch_path / "artifacts").glob("*/*/*.json"))
    captured = capsys.readouterr()
    assert captured.out == ""
    assert str(source) in captured.err
    assert all(
        path.read_bytes().startswith("Ångström 水\n".encode())
        for path in (scratch_path / "artifacts").glob("*/*/A.txt")
    )


def test_invalid_offline_json_creates_no_artifacts(scratch_path, monkeypatch, capsys):
    source = scratch_path / "bad.json"
    source.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(sys, "argv", ["generator", "export", str(source)])

    assert cli.main() == 1

    assert not (scratch_path / "artifacts").exists()
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("arguments_source", ["f5", "bare", "primo", "configured"])
def test_default_arguments_use_latest_digest_and_run_full_generation(
    scratch_path, monkeypatch, fake_studio, primo_document, arguments_source
):
    project = ET.parse(ROOT / "StructuredPromptGenerator.pyproj")
    arguments = project.findtext(".//{*}CommandLineArguments", default="")
    argv = (
        shlex.split(arguments)
        if arguments_source == "f5"
        else ["primo"]
        if arguments_source == "primo"
        else []
    )
    news_dir = scratch_path / "positive-news"
    news_dir.mkdir()
    monkeypatch.setattr(cli, "POSITIVE_NEWS_DIR", news_dir)
    date = "2026-12-03"
    stories = [
        {
            "headline": f"Latest story {index}",
            "source": "Example News",
            "link": f"https://example.org/stories/{index}",
            "country": "Sweden",
            "topic": "Education",
            "published_date": date,
        }
        for index in range(1, 7)
    ]
    stories[0]["headline"] += "\r\ncontinues on another line"
    digest = news_dir / f"positive-news-{date}.json"
    digest.write_text(
        json.dumps({"date": date, "timezone": "Europe/Stockholm", "stories": stories}),
        encoding="utf-8",
    )
    (news_dir / "positive-news-2026-12-02.json").write_text("{}", encoding="utf-8")
    (news_dir / "positive-news-draft.json").write_text("{}", encoding="utf-8")
    if arguments_source == "configured":
        cli.CONFIG_PATH.write_text(
            f'[primo]\ninput_file = "{digest.relative_to(scratch_path).as_posix()}"\n',
            encoding="utf-8",
        )
        (news_dir / "positive-news-2026-12-04.json").write_text("{}", encoding="utf-8")
    for concept in primo_document["batch"]["concepts"]:
        concept["news_ids"] = [f"{date}-1"]
    send, requests = fake_studio
    monkeypatch.setenv("LM_STUDIO_MODEL", "old-qwen")
    monkeypatch.setattr(cli, "loaded_model_ids", lambda **kwargs: ["gemma-4-12b"])
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(
        cli, "request_completion", lambda request, **kwargs: send(request)
    )
    monkeypatch.setattr(sys, "argv", ["generator", *argv])

    assert cli.main() == 0

    assert len(requests) == 9
    news = json.loads(requests[0]["messages"][1]["content"])["news"]
    assert [story["headline"] for story in news] == [
        story["headline"] for story in stories[:4]
    ]
    assert news[0]["url"] == stories[0]["link"]
    assert "Example News" in news[0]["summary"]
    [saved] = (scratch_path / "artifacts").glob("*/*/*-primo.json")
    assert len(json.loads(saved.read_text(encoding="utf-8"))["primos"]) == 16
    assert (saved.parent / "headlines.txt").read_bytes() == (
        b"Latest story 1 continues on another line\n"
        b"Latest story 2\nLatest story 3\nLatest story 4\n"
    )
    assert {request["model"] for request in requests} == {"gemma-4-12b"}
    assert len(list((scratch_path / "artifacts").glob("*/*/*.json"))) == 2
    assert len(list((scratch_path / "artifacts").glob("*/*/*.txt"))) == 5
    [metadata_path] = (scratch_path / "artifacts").glob("*/*/*-metadata.json")
    metadata = json.loads(metadata_path.read_text("utf-8"))
    assert metadata["completion_tokens"] is None
    assert metadata["requested_model"] == "gemma-4-12b"


@pytest.mark.parametrize(
    ("digest_content", "error"),
    [(None, "No positive-news-"), ("{}", "Invalid ")],
)
def test_default_primo_stops_before_model_discovery_when_digest_is_unusable(
    scratch_path, monkeypatch, capsys, digest_content, error
):
    if digest_content is not None:
        (scratch_path / "positive-news-2026-12-03.json").write_text(
            digest_content, encoding="utf-8"
        )
    monkeypatch.setattr(cli, "POSITIVE_NEWS_DIR", scratch_path)
    monkeypatch.setattr(sys, "argv", ["generator"])

    def unexpected_model_discovery(**kwargs):
        pytest.fail("Model discovery must wait for a usable digest")

    monkeypatch.setattr(cli, "loaded_model_ids", unexpected_model_discovery)

    assert cli.main() == 1
    assert error in capsys.readouterr().err


@pytest.mark.parametrize(
    ("loaded", "args", "error"),
    [
        (["gemma", "qwen"], [], "Multiple language models are loaded"),
        (["gemma"], ["--model", "qwen"], "Requested model is not loaded"),
    ],
)
def test_cli_rejects_model_selection_before_inference(
    scratch_path, monkeypatch, capsys, loaded, args, error
):
    seed = scratch_path / "seed.json"
    seed.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["generator", "concepts", str(seed), *args])
    monkeypatch.setattr(cli, "loaded_model_ids", lambda **kwargs: loaded)
    monkeypatch.setattr(
        cli, "request_completion", lambda *a, **kw: pytest.fail("inference called")
    )

    assert cli.main() == 1
    assert error in capsys.readouterr().err


def test_default_primo_stops_when_loaded_model_returns_invalid_output(
    scratch_path, monkeypatch, capsys, primo_document
):
    monkeypatch.setattr(sys, "argv", ["generator"])
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path)
    monkeypatch.setattr(
        cli,
        "load_latest_news",
        lambda *args: (ROOT / "digest.json", {"news": primo_document["batch"]["news"]}),
    )
    monkeypatch.setattr(cli, "loaded_model_ids", lambda **kwargs: ["gemma-4"])
    monkeypatch.setattr(cli, "load_model", lambda *a, **kw: pytest.fail("model loaded"))

    def complete(payload, **kwargs):
        assert payload["model"] == "gemma-4"
        return {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}

    monkeypatch.setattr(cli, "request_completion", complete)

    assert cli.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "gemma-4" in captured.err
    [line] = (scratch_path / "primo-failures.jsonl").read_text("utf-8").splitlines()
    failure = json.loads(line)
    assert "gemma-4" in failure["error"]
    assert "Invalid concepts output" in failure["error"]
    assert failure["elapsed_seconds"] >= 0


def test_primo_loads_configured_model_when_no_model_is_loaded(
    scratch_path, monkeypatch, capsys, fake_studio
):
    config = scratch_path / "config.toml"
    config.write_text(
        '[lm_studio]\nfallback_model = "custom-fallback"\n', encoding="utf-8"
    )
    monkeypatch.setattr(cli, "CONFIG_PATH", config)
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(cli, "loaded_model_ids", lambda **kwargs: [])
    loads = []
    requests = []
    send, _ = fake_studio

    def load(model, **kwargs):
        loads.append(model)
        return "fallback-instance"

    def complete(payload, **kwargs):
        model = payload["model"]
        stage = payload["response_format"]["json_schema"]["name"]
        requests.append((model, stage))
        return send(payload)

    monkeypatch.setattr(cli, "load_model", load)
    monkeypatch.setattr(cli, "request_completion", complete)
    monkeypatch.setattr(
        sys,
        "argv",
        ["generator", "primo", str(ROOT / "tests/fixtures/concepts-input.json")],
    )

    assert cli.main() == 0

    assert loads == ["custom-fallback"]
    assert (
        requests
        == [("fallback-instance", "concepts")] + [("fallback-instance", "styles")] * 8
    )
    metadata = json.loads(capsys.readouterr().out)["metadata"]
    assert metadata["requested_model"] == "fallback-instance"
    assert len(metadata["calls"]) == 9
    assert metadata["fallback"]["previous_model"] is None


@pytest.mark.parametrize("explicit", [False, True])
def test_bad_input_or_explicit_choice_does_not_load_fallback(
    scratch_path, monkeypatch, explicit
):
    source = scratch_path / "bad.json"
    source.write_text("{}", encoding="utf-8")
    args = ["--model", "gemma"] if explicit else []
    seed = ROOT / "tests/fixtures/concepts-input.json" if explicit else source
    monkeypatch.setattr(sys, "argv", ["generator", "concepts", str(seed), *args])
    monkeypatch.setattr(
        cli, "loaded_model_ids", lambda **kwargs: ["gemma"] if explicit else []
    )
    monkeypatch.setattr(cli, "load_model", lambda *a, **kw: pytest.fail("model loaded"))
    monkeypatch.setattr(cli, "request_completion", lambda *a, **kw: {})

    assert cli.main() == 1


@pytest.mark.usefixtures("loaded_fake_model")
@pytest.mark.parametrize("failure", ["generation", "saving"])
def test_cli_failure_reports_error_without_success_output(
    scratch_path, monkeypatch, capsys, primo_document, failure
):
    seed = scratch_path / "seed.json"
    seed.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["generator", "primo", str(seed), "--model", "fake"]
    )
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")

    def fail(*args, **kwargs):
        if failure == "generation":
            raise GenerationError("simulated model failure")
        raise OSError("simulated write failure")

    if failure == "generation":
        monkeypatch.setattr(cli, "generate_primo", fail)
    else:
        monkeypatch.setattr(cli, "generate_primo", lambda *a, **kw: primo_document)
        monkeypatch.setattr(cli, "save_artifacts", fail)

    assert cli.main() == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "simulated" in captured.err and "Saved" not in captured.err


@pytest.mark.usefixtures("loaded_fake_model")
@pytest.mark.parametrize("override_input", [False, True])
def test_default_primo_uses_configured_seed_and_completion_settings(
    scratch_path, monkeypatch, primo_document, fake_studio, override_input
):
    send, requests = fake_studio
    seed = {"news": primo_document["batch"]["news"]}
    seed_path = scratch_path / ("override.json" if override_input else "custom.json")
    seed_path.write_text(json.dumps(seed), encoding="utf-8")
    config = scratch_path / "config.toml"
    config.write_text(
        '[primo]\ninput_file = "custom.json"\nstyle_direction = "experimental"\n'
        "[generation]\ntemperature = 0.6\nmax_tokens = 2048\n"
        'concept_reasoning = "low"\nstyle_reasoning = "high"\n'
        '[lm_studio]\nmodel = "fake"\nbase_url = "http://localhost:9000/v1"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(cli, "CONFIG_PATH", config)
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    args = ["primo", str(seed_path)] if override_input else []
    monkeypatch.setattr(
        sys, "argv", ["generator", *args, "--style-reasoning", "medium"]
    )

    def complete(payload, *, base_url, **kwargs):
        assert base_url == "http://localhost:9000/v1"
        return send(payload)

    monkeypatch.setattr(cli, "request_completion", complete)

    assert cli.main() == 0
    assert json.loads(requests[0]["messages"][1]["content"]) == seed
    assert requests[0]["reasoning_effort"] == "low"
    assert all(request["reasoning_effort"] == "medium" for request in requests[1:])
    assert all(request["temperature"] == 0.6 for request in requests)
    assert all(request["max_tokens"] == 2048 for request in requests)
    assert json.loads(requests[1]["messages"][1]["content"])["style_direction"] == (
        "experimental"
    )


@pytest.mark.parametrize(
    ("section", "assignment", "key"),
    [
        ("primo", 'input_file = ""', "input_file"),
        ("primo", 'style_direction = "unknown"', "style_direction"),
        ("generation", "temperature = nan", "temperature"),
        ("generation", "max_tokens = true", "max_tokens"),
    ],
)
def test_invalid_settings_stop_before_model_discovery(
    scratch_path, monkeypatch, capsys, section, assignment, key
):
    config = scratch_path / "config.toml"
    config.write_text(f"[{section}]\n{assignment}\n", encoding="utf-8")
    monkeypatch.setattr(cli, "CONFIG_PATH", config)
    monkeypatch.setattr(sys, "argv", ["generator"])

    def discover(**kwargs):
        pytest.fail("Invalid settings must stop before contacting LM Studio")

    monkeypatch.setattr(cli, "loaded_model_ids", discover)

    assert cli.main() == 1
    assert f"{section}.{key}" in capsys.readouterr().err
