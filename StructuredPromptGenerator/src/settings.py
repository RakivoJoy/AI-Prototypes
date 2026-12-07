"""Read project configuration for the command-line generation workflows."""

import tomllib
from dataclasses import dataclass
from math import inf
from pathlib import Path
from urllib.parse import urlsplit

from src.generation import DEFAULT_MAX_TOKENS, DEFAULT_TEMPERATURE, GenerationError
from src.lm_studio import DEFAULT_BASE_URL

STYLE_DIRECTIONS = ("balanced", "traditional", "experimental")


@dataclass(frozen=True)
class Settings:
    input_file: Path | None
    style_direction: str
    concept_reasoning: str
    style_reasoning: str
    temperature: float
    max_tokens: int
    base_url: str
    model: str | None
    fallback_model: str | None


def load_settings(path: Path) -> Settings:
    """Load generation defaults and resolve input paths relative to the TOML file."""
    try:
        with path.open("rb") as file:
            config = tomllib.load(file)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as error:
        raise GenerationError(f"Could not read settings at {path}: {error}") from error

    def invalid(key: str, expected: str) -> GenerationError:
        return GenerationError(f"Invalid {key} in {path}. Expected {expected}.")

    for section in ("primo", "generation", "lm_studio"):
        if not isinstance(config.get(section, {}), dict):
            raise invalid(section, "a TOML table")
    primo = config.get("primo", {})
    generation = config.get("generation", {})
    server = config.get("lm_studio", {})

    def nonblank(section: str, key: str, default: str = "") -> str:
        value = config.get(section, {}).get(key, default)
        if not isinstance(value, str) or not value.strip():
            raise invalid(f"{section}.{key}", "a nonblank string")
        return value.strip()

    input_file = None
    if "input_file" in primo:
        input_name = nonblank("primo", "input_file")
        if "\0" in input_name:
            raise invalid("primo.input_file", "a file path")
        input_file = path.parent / input_name
    direction = primo.get("style_direction", "balanced")
    if direction not in STYLE_DIRECTIONS:
        raise invalid("primo.style_direction", ", ".join(STYLE_DIRECTIONS))
    temperature = generation.get("temperature", DEFAULT_TEMPERATURE)
    if type(temperature) not in (int, float) or not 0 <= temperature < inf:
        raise invalid("generation.temperature", "a finite, nonnegative number")
    max_tokens = generation.get("max_tokens", DEFAULT_MAX_TOKENS)
    if type(max_tokens) is not int or max_tokens < 1:
        raise invalid("generation.max_tokens", "a positive integer")
    base_url = nonblank("lm_studio", "base_url", DEFAULT_BASE_URL)
    try:
        url = urlsplit(base_url)
        valid_url = url.scheme in ("http", "https") and bool(url.hostname)
        valid_url = valid_url and url.username is None and url.password is None
        valid_url = valid_url and (url.port is None or url.port > 0)
    except ValueError:
        valid_url = False
    if not valid_url or any(char.isspace() for char in base_url):
        raise invalid("lm_studio.base_url", "an HTTP(S) URL without credentials")
    return Settings(
        input_file=input_file,
        style_direction=direction,
        concept_reasoning=nonblank("generation", "concept_reasoning", "none"),
        style_reasoning=nonblank("generation", "style_reasoning", "none"),
        temperature=temperature,
        max_tokens=max_tokens,
        base_url=base_url,
        model=nonblank("lm_studio", "model") if "model" in server else None,
        fallback_model=(
            nonblank("lm_studio", "fallback_model")
            if "fallback_model" in server
            else None
        ),
    )
