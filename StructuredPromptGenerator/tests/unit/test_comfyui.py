import io
import json

from src import comfyui


def test_queues_configured_workflow(tmp_path, monkeypatch, capsys):
    workflow = {"12": {"class_type": "SaveImage", "inputs": {}}}
    (tmp_path / "my workflow.json").write_text(json.dumps(workflow), "utf-8")
    config = tmp_path / "config.toml"
    config.write_text(
        '[comfyui]\nbase_url = "http://localhost:9000/"\n'
        'workflow_file = "my workflow.json"\n',
        "utf-8",
    )
    requests = []

    def submit(request, *, timeout):
        requests.append((request.method, request.full_url, json.loads(request.data)))
        return io.BytesIO(b'{"prompt_id": "job-123"}')

    monkeypatch.setattr(comfyui, "urlopen", submit)

    assert comfyui.main(config) == 0
    assert requests == [("POST", "http://localhost:9000/prompt", {"prompt": workflow})]
    assert "job-123" in capsys.readouterr().out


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
