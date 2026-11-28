"""Save timestamped generation results under UTC hour directories."""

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

    `primo` saves JSON and four exports; `export` saves only the four exports.
    Optional generation metadata shares the output prefix. The main JSON is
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
    directory = root / moment.strftime("%Y-%m-%d-%H")
    files = {f"artwork-element-{letter}.txt": text for letter, text in texts.items()}
    if task != "export":
        files[f"{task}.json"] = (
            json.dumps(document, indent=2, ensure_ascii=False) + "\n"
        )
    directory.mkdir(parents=True, exist_ok=True)
    for sequence in count(1):
        prefix = timestamp if sequence == 1 else f"{timestamp}_{sequence:03d}"
        # Reserve the entire prefix, even for writers with different file types.
        reservation = directory / f".{prefix}.saving"
        try:
            reservation.mkdir()
        except FileExistsError:
            continue
        try:
            if not any(directory.glob(f"{prefix}-*")):
                return _write_files(directory, prefix, files, metadata)
        finally:
            reservation.rmdir()


def _write_files(
    directory: Path,
    prefix: str,
    files: dict[str, str],
    metadata: JsonObject | None,
) -> list[Path]:
    if metadata is not None:
        output_files = {}
        for name, content in files.items():
            size = len(content.encode("utf-8"))
            output_files[f"{prefix}-{name}"] = {
                "bytes": size,
                "estimated_tokens": (size + 3) // 4,
            }
        metadata_json = json.dumps(
            {**metadata, "output_files": output_files}, indent=2, ensure_ascii=False
        )
        files = {"metadata.json": metadata_json + "\n", **files}
    created = []
    try:
        for name, content in files.items():
            destination = directory / f"{prefix}-{name}"
            with destination.open("x", encoding="utf-8", newline="\n") as artifact:
                created.append(destination)
                artifact.write(content)
    except (OSError, UnicodeError):
        # Only remove paths successfully created by this call, never collisions.
        for path in reversed(created):
            path.unlink()
        raise
    return created
