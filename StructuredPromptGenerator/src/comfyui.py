"""Queue a configured workflow on a running ComfyUI server."""

import json
import sys
import tomllib
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

CONFIG_FILE = Path(__file__).resolve().parents[1] / "config.toml"
RUN_COUNT = 16
SEED_RANGE = 2**64


def main(config_file: Path = CONFIG_FILE) -> int:
    """Queue sixteen seeded runs and print each accepted prompt ID."""
    queued = 0
    try:
        with config_file.open("rb") as file:
            settings = tomllib.load(file).get("comfyui", {})
        local_file = config_file.with_name("config.local.toml")
        try:
            local = local_file.open("rb")
        except FileNotFoundError:
            overrides = {}
        else:
            with local:
                overrides = tomllib.load(local).get("comfyui", {})
        for path, table in ((config_file, settings), (local_file, overrides)):
            if not isinstance(table, dict):
                raise TypeError(f"Expected a [comfyui] table in {path}.")
        settings = {**settings, **overrides}

        workflow_file = settings.get("workflow_file")
        if not isinstance(workflow_file, str) or not workflow_file.strip():
            raise ValueError(
                f"Set comfyui.workflow_file in {config_file} or {local_file}."
            )
        workflow_path = config_file.parent / workflow_file

        base_url = settings.get("base_url")
        if not isinstance(base_url, str):
            raise TypeError("Set comfyui.base_url to the ComfyUI server URL.")
        url = urlsplit(base_url)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or url.query
            or url.fragment
        ):
            raise ValueError("Set comfyui.base_url to an HTTP(S) server URL.")

        workflow = json.loads(workflow_path.read_text(encoding="utf-8-sig"))
        if (
            not isinstance(workflow, dict)
            or not workflow
            or not all(
                isinstance(node, dict)
                and isinstance(node.get("class_type"), str)
                and isinstance(node.get("inputs"), dict)
                for node in workflow.values()
            )
        ):
            raise ValueError(f"{workflow_path}: use File > Export Workflow (API).")

        seeds = [
            (node["inputs"], key, value)
            for node in workflow.values()
            for key, value in node["inputs"].items()
            if key in ("seed", "noise_seed") and type(value) is int
        ]
        if not seeds:
            raise ValueError(
                f"{workflow_path}: expected an integer seed or noise_seed."
            )

        for offset in range(RUN_COUNT):
            for inputs, key, initial in seeds:
                inputs[key] = (initial + offset) % SEED_RANGE
            request = Request(
                f"{base_url.rstrip('/')}/prompt",
                data=json.dumps({"prompt": workflow}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=30) as response:
                result = json.load(response)
            prompt_id = result.get("prompt_id") if isinstance(result, dict) else None
            if not isinstance(prompt_id, str) or not prompt_id:
                raise ValueError("ComfyUI returned no prompt ID.")
            queued += 1
            print(f"Queued {workflow_path.name} ({queued}/{RUN_COUNT}) ({prompt_id})")
    except HTTPError as error:
        with error:
            detail = error.read().decode("utf-8", errors="replace")
        print(
            f"Queued {queued}/{RUN_COUNT} before ComfyUI returned "
            f"HTTP {error.code}: {detail}",
            file=sys.stderr,
        )
        return 1
    except (OSError, TypeError, ValueError) as error:
        print(
            f"Queued {queued}/{RUN_COUNT}. Could not continue: {error}", file=sys.stderr
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
