"""Save each generation result in its own run directory under a UTC hour."""

import json
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from src.exports import element_lines, element_texts
from src.generation import GenerationError, JsonObject


def save_primo_checkpoint(root: Path, index: int, items: list[JsonObject]) -> None:
    """Publish one validated response and its element text before the next call."""
    stage = "concepts" if index == 0 else "styles"
    directory = root / (stage if index == 0 else f"{stage}-{index:02d}")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".checkpoint-", dir=root) as temp:
        staged = Path(temp) / directory.name
        staged.mkdir()
        for letter in "AB" if index == 0 else "CD":
            (staged / f"{letter}.txt").write_text(
                element_lines(items, letter), encoding="utf-8", newline="\n"
            )
        (staged / f"{stage}.json").write_text(
            json.dumps({stage: items}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        staged.rename(directory)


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
        paths = _write_files(directory, files, metadata)
        if task == "primo":
            _publish_latest(paths, root / "latest", prefix=f"{run_name}-")
        return paths


def _publish_latest(paths: list[Path], latest: Path, *, prefix: str) -> None:
    """Stage complete copies before replacing the stable paths."""
    latest.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix=".latest-", dir=latest.parent) as temp:
        staged = Path(temp)
        names = [path.name.removeprefix(prefix) for path in paths]
        for path, name in zip(paths, names, strict=True):
            copyfile(path, staged / name)
        for name in names:
            (staged / name).replace(latest / name)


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
