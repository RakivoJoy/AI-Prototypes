"""Save each generation result in its own run directory under a UTC hour."""

import json
from datetime import UTC, datetime
from itertools import count
from pathlib import Path

from src.exports import element_texts
from src.generation import GenerationError, JsonObject


def save_artifacts(
    document: JsonObject,
    *,
    task: str,
    root: Path,
    saved_at: datetime | None = None,
    metadata: JsonObject | None = None,
) -> list[Path]:
    """Save a complete file set, preserving prior files and cleaning up on error.

    `primo` saves JSON, four element files, and four source headlines.
    `export` saves only the element files. The main JSON is
    written last so its presence signals completion of a generated set.
    This is ordinary filesystem I/O, not a transaction against process crashes.
    """
    if task not in ("concepts", "styles", "primo", "export", "evaluation"):
        raise GenerationError("Unknown artifact task")
    texts = element_texts(document) if task in ("primo", "export") else {}
    moment = saved_at if saved_at is not None else datetime.now(UTC)
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise GenerationError("Artifact timestamp must include a timezone")
    moment = moment.astimezone(UTC)
    timestamp = moment.strftime("%Y%m%dT%H%M%S")
    hour = root / moment.strftime("%Y-%m-%d-%H")
    files = {f"{letter}.txt": text for letter, text in texts.items()}
    if task == "primo":
        files["headlines.txt"] = "".join(
            " ".join(story["headline"].splitlines()) + "\n"
            for story in document["batch"]["news"][:4]
        )
    if task != "export":
        result = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    hour.mkdir(parents=True, exist_ok=True)
    for sequence in count(1):
        run_name = timestamp if sequence == 1 else f"{timestamp}_{sequence:03d}"
        directory = hour / run_name
        try:
            directory.mkdir()
        except FileExistsError:
            continue
        if task != "export":
            files[f"{run_name}-{task}.json"] = result
        return _write_files(directory, files, metadata)


def _write_files(
    directory: Path,
    files: dict[str, str],
    metadata: JsonObject | None,
) -> list[Path]:
    created = []
    try:
        if metadata is not None:
            output_files = {}
            for name, content in files.items():
                size = len(content.encode("utf-8"))
                output_files[name] = {
                    "bytes": size,
                    "estimated_tokens": (size + 3) // 4,
                }
            metadata_json = json.dumps(
                {**metadata, "output_files": output_files}, indent=2, ensure_ascii=False
            )
            files = {f"{directory.name}-metadata.json": metadata_json + "\n", **files}
        for name, content in files.items():
            destination = directory / name
            with destination.open("x", encoding="utf-8", newline="\n") as artifact:
                created.append(destination)
                artifact.write(content)
    except (OSError, TypeError, ValueError):
        for path in reversed(created):
            path.unlink()
        directory.rmdir()
        raise
    return created
