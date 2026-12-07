"""Adapt the latest Positive News digest to the concepts input contract."""

import json
import re
from pathlib import Path

from src.generation import GenerationError, JsonObject, _read_schema, _validate


def is_news_digest(path: Path) -> bool:
    """Identify a file using the dated Positive News naming convention."""
    return re.fullmatch(r"positive-news-\d{4}-\d{2}-\d{2}\.json", path.name) is not None


def load_latest_news(directory: Path) -> tuple[Path, JsonObject]:
    """Return the latest dated digest path and a seed using its first four stories."""
    candidates = (
        path
        for path in directory.glob("positive-news-*.json")
        if is_news_digest(path) and path.is_file()
    )
    latest = max(candidates, key=lambda path: path.name, default=None)
    if latest is None:
        raise GenerationError(f"No positive-news-YYYY-MM-DD.json files in {directory}")
    return latest, load_news_digest(latest)


def load_news_digest(path: Path) -> JsonObject:
    """Adapt a dated Positive News digest to the concepts input contract."""
    try:
        digest = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise GenerationError(f"Could not read a UTF-8 JSON file at {path}") from None
    _validate(digest, _read_schema("positive-news"), str(path), check_formats=True)
    date = digest["date"]
    if path.stem != f"positive-news-{date}":
        raise GenerationError(f"Digest date does not match the filename at {path}")
    if len(digest["stories"]) < 4:
        raise GenerationError(f"Expected at least four stories in {path}")
    news = [
        {
            "id": f"{date}-{index}",
            "headline": story["headline"],
            "summary": (
                f"Topic: {story['topic']}. Country: {story['country']}. "
                f"Source: {story['source']}. Published: {story['published_date']}."
            ),
            "url": story["link"],
        }
        for index, story in enumerate(digest["stories"][:4], start=1)
    ]
    return {"news": news}
