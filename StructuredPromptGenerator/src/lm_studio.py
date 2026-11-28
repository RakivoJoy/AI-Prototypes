"""HTTP transport for the local LM Studio server."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.generation import GenerationError, JsonObject


def loaded_model_ids(
    *, base_url: str, token: str | None = None, timeout: float = 10
) -> list[str]:
    """Return loaded language model instance IDs from LM Studio's native API."""
    server_url = base_url.rstrip("/").removesuffix("/v1")
    request = Request(f"{server_url}/api/v1/models", headers=_headers(token))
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


def request_completion(
    payload: JsonObject,
    *,
    base_url: str,
    token: str | None = None,
    timeout: float = 120,
) -> object:
    """Send a non-streaming request to LM Studio's chat completions endpoint."""
    # urllib sends a POST when a request includes a body.
    request = Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={**_headers(token), "Content-Type": "application/json"},
    )
    return _request_json(request, timeout=timeout)


def _headers(token: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


def _request_json(request: Request, *, timeout: float) -> object:
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        # Retain the status for diagnosis without echoing the provider's response body.
        error.close()
        raise GenerationError(f"LM Studio returned HTTP {error.code}") from None
    except (URLError, TimeoutError):
        raise GenerationError(
            "Could not reach LM Studio or request timed out"
        ) from None
    except (UnicodeError, json.JSONDecodeError):
        raise GenerationError("LM Studio returned an invalid JSON response") from None
