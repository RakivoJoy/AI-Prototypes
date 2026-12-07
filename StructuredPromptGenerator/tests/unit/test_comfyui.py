import io
import json

import pytest

from src import comfyui


@pytest.mark.parametrize("use_local_config", [False, True])
def test_queues_sixteen_runs_with_distinct_seeds(
    tmp_path, monkeypatch, capsys, use_local_config
):
    workflow = {
        "3": {"class_type": "KSampler", "inputs": {"seed": 100}},
        "4": {"class_type": "RandomNoise", "inputs": {"noise_seed": 200}},
        "12": {"class_type": "SaveImage", "inputs": {"images": ["3", 0]}},
    }
    export = tmp_path / "my workflow.json"
    export.write_text(json.dumps(workflow), "utf-8")
    config = tmp_path / "config.toml"
    shared_workflow = "missing.json" if use_local_config else export.name
    config.write_text(
        '[comfyui]\nbase_url = "http://localhost:9000/"\n'
        f'workflow_file = "{shared_workflow}"\n',
        "utf-8",
    )
    if use_local_config:
        config.with_name("config.local.toml").write_text(
            f'[comfyui]\nworkflow_file = "{export.name}"\n', "utf-8"
        )
    requests = []

    def submit(request, *, timeout):
        requests.append((request.method, request.full_url, json.loads(request.data)))
        return io.BytesIO(json.dumps({"prompt_id": f"job-{len(requests)}"}).encode())

    monkeypatch.setattr(comfyui, "urlopen", submit)

    assert comfyui.main(config) == 0
    assert len(requests) == 16
    for offset, (method, url, body) in enumerate(requests):
        assert (method, url) == ("POST", "http://localhost:9000/prompt")
        prompt = body["prompt"]
        assert prompt["3"]["inputs"]["seed"] == 100 + offset
        assert prompt["4"]["inputs"]["noise_seed"] == 200 + offset
        assert prompt["12"] == workflow["12"]
    assert json.loads(export.read_text("utf-8")) == workflow
    output = capsys.readouterr().out
    assert "(1/16)" in output and "job-1)" in output
    assert "(16/16)" in output and "job-16)" in output


def test_rejects_editor_export_before_submission(tmp_path, monkeypatch, capsys):
    (tmp_path / "workflow.json").write_text('{"nodes": [], "links": []}', "utf-8")
    config = tmp_path / "config.toml"
    config.write_text(
        '[comfyui]\nbase_url = "http://localhost:8188"\n'
        'workflow_file = "workflow.json"\n',
        "utf-8",
    )

    def submit(*args, **kwargs):
        raise AssertionError("Invalid workflow reached the server")

    monkeypatch.setattr(comfyui, "urlopen", submit)

    assert comfyui.main(config) == 1
    assert "Export Workflow (API)" in capsys.readouterr().err
