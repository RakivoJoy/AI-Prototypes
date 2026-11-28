"""HTTP transport for the local LM Studio server."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.generation import GenerationError, JsonObject


def request_completion(
    payload: JsonObject,
    *,
    base_url: str,
    token: str | None = None,
    timeout: float = 120,
) -> object:
    """Send a non-streaming request to LM Studio's chat completions endpoint."""
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    # urllib sends a POST when a request includes a body.
    request = Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        # Retain the status for diagnosis without echoing the provider's response body.
        error.close()
        raise GenerationError(f"LM Studio returned HTTP {error.code}") from None
    except (URLError, TimeoutError):
        raise GenerationError(
            f"Could not reach LM Studio at {base_url} or request timed out"
        ) from None
    except (UnicodeError, json.JSONDecodeError):
        raise GenerationError("LM Studio returned an invalid JSON response") from None
