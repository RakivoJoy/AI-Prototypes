"""HTTP transport for the local LM Studio server."""

import json
import subprocess
from concurrent.futures import Future, wait
from http.client import HTTPException
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.generation import GenerationError, JsonObject, ModelFailure

DEFAULT_BASE_URL = "http://127.0.0.1:1234/v1"


def loaded_model_ids(
    *, base_url: str, token: str | None = None, timeout: float = 10
) -> list[str]:
    """Return loaded language model instance IDs from LM Studio's native API."""
    request = Request(_models_url(base_url), headers=_headers(token))
    try:
        response = _request_json(request, timeout=timeout)
    except GenerationError as error:
        raise GenerationError(
            f"Could not list loaded LM Studio models: {error}"
        ) from None

    models = response.get("models") if isinstance(response, dict) else None
    if not isinstance(models, list):
        raise GenerationError("Invalid LM Studio model list")
    ids: list[str] = []
    for model in models:
        if not isinstance(model, dict) or not isinstance(model.get("type"), str):
            raise GenerationError("Invalid LM Studio model list")
        if model["type"] != "llm":
            continue
        instances = model.get("loaded_instances")
        if not isinstance(instances, list):
            raise GenerationError(
                "Invalid LM Studio model list: missing loaded instances"
            )
        for instance in instances:
            model_id = instance.get("id") if isinstance(instance, dict) else None
            if not isinstance(model_id, str) or not model_id.strip():
                raise GenerationError(
                    "Invalid LM Studio model list: missing instance ID"
                )
            ids.append(model_id)
    return ids


def load_model(
    model: str, *, base_url: str, token: str | None = None, timeout: float = 120
) -> str:
    """Load a locally available language model and return the serving instance ID."""
    request = Request(
        f"{_models_url(base_url)}/load",
        data=json.dumps({"model": model}).encode("utf-8"),
        headers={**_headers(token), "Content-Type": "application/json"},
    )
    try:
        response = _request_json(request, timeout=timeout)
    except GenerationError as error:
        raise GenerationError(
            f"Could not load fallback model {model}: {error}"
        ) from None
    if (
        isinstance(response, dict)
        and response.get("status") == "loaded"
        and response.get("type") == "llm"
    ):
        instance_id = response.get("instance_id")
        if isinstance(instance_id, str) and instance_id.strip():
            return instance_id
    raise GenerationError(
        "Invalid LM Studio load response: expected a loaded language model ID"
    )


def _models_url(base_url: str) -> str:
    return f"{base_url.rstrip('/').removesuffix('/v1')}/api/v1/models"


def request_completion(
    payload: JsonObject,
    *,
    base_url: str,
    token: str | None = None,
    timeout: float | None = 120,
    monitor: bool = False,
) -> object:
    """Send a non-streaming request to LM Studio's chat completions endpoint."""
    if monitor:
        return request_monitored_completion(payload, base_url=base_url, token=token)
    # urllib sends a POST when a request includes a body.
    request = Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={**_headers(token), "Content-Type": "application/json"},
    )
    return _request_json(request, timeout=timeout)


def request_monitored_completion(
    payload: JsonObject,
    *,
    base_url: str,
    token: str | None = None,
    poll_interval: float = 30,
) -> object:
    """Keep the original completion open while checking LM Studio periodically."""
    response: Future[object] = Future()

    def complete() -> None:
        try:
            response.set_result(
                request_completion(
                    payload, base_url=base_url, token=token, timeout=None
                )
            )
        except Exception as error:  # noqa: BLE001 - Propagate worker errors to the caller.
            response.set_exception(error)

    # A failed health check must let the CLI exit even if the socket is still open.
    Thread(target=complete, daemon=True).start()
    model = payload["model"]
    was_idle = False
    while not wait([response], timeout=poll_interval).done:
        try:
            loaded = loaded_model_ids(base_url=base_url, token=token)
        except GenerationError as error:
            if response.done():
                break
            raise ModelFailure(f"LM Studio health check failed: {error}") from None
        if response.done():
            break
        if model not in loaded:
            raise ModelFailure("LM Studio no longer reports the requested model loaded")
        idle = base_url.rstrip("/") == DEFAULT_BASE_URL and _local_model_is_idle(model)
        if idle and was_idle and not response.done():
            raise ModelFailure(
                "LM Studio reports the model idle with no queued requests"
            )
        was_idle = idle
    return response.result()


def _local_model_is_idle(model: str) -> bool:
    # The local CLI reports model-wide status. Other endpoints use the HTTP check only.
    try:
        result = subprocess.run(
            ["lms", "ps", "--json"], capture_output=True, timeout=5, check=True
        )
        models = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, UnicodeError, json.JSONDecodeError):
        return False
    return isinstance(models, list) and any(
        isinstance(entry, dict)
        and entry.get("identifier") == model
        and entry.get("status") == "idle"
        and entry.get("queued") == 0
        for entry in models
    )


def _headers(token: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


def _request_json(request: Request, *, timeout: float | None) -> object:
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        # Retain the status for diagnosis without echoing the provider's response body.
        error.close()
        error_type = GenerationError if error.code in (401, 403) else ModelFailure
        raise error_type(f"LM Studio returned HTTP {error.code}") from None
    except (OSError, HTTPException):
        raise ModelFailure("Could not reach LM Studio or request timed out") from None
    except (UnicodeError, json.JSONDecodeError):
        raise ModelFailure("LM Studio returned an invalid JSON response") from None
