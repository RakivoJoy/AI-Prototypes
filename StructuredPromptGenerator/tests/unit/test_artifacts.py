"""Check hourly storage and failure handling independently of model calls."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.artifacts import save_artifacts


def test_same_hour_shares_folder_and_different_hours_do_not(scratch_path):
    first = save_artifacts(
        {"example": 1},
        task="concepts",
        root=scratch_path,
        saved_at=datetime(2026, 11, 28, 12, 59, tzinfo=UTC),
    )
    second = save_artifacts(
        {"example": 2},
        task="concepts",
        root=scratch_path,
        saved_at=datetime(2026, 11, 28, 12, 59, 1, tzinfo=UTC),
    )
    third = save_artifacts(
        {"example": 3},
        task="concepts",
        root=scratch_path,
        saved_at=datetime(2026, 11, 28, 13, tzinfo=UTC),
    )

    hour = scratch_path / "2026-11-28-12"
    assert first[0].parent == hour / "20261128T125900"
    assert second[0].parent == hour / "20261128T125901"
    assert third[0].parent == scratch_path / "2026-11-28-13" / "20261128T130000"


def test_same_second_saves_sort_in_separate_groups(scratch_path, primo_document):
    moment = datetime(2026, 11, 28, 12, tzinfo=UTC)
    original = save_artifacts(
        primo_document, task="primo", root=scratch_path, saved_at=moment
    )
    contents = {p: p.read_bytes() for p in original}

    second = save_artifacts(
        primo_document, task="export", root=scratch_path, saved_at=moment
    )

    assert {p.name for p in original} == {
        "20261128T120000-primo.json",
        "headlines.txt",
        *(f"{letter}.txt" for letter in "ABCD"),
    }
    assert {p.name for p in second} == {f"{letter}.txt" for letter in "ABCD"}
    assert {p.parent.name for p in second} == {"20261128T120000_002"}
    assert max(original) < min(second)
    assert {p: p.read_bytes() for p in original} == contents


def test_primo_refreshes_stable_latest_files(scratch_path, primo_document):
    first = save_artifacts(primo_document, task="primo", root=scratch_path, metadata={})
    primo_document["batch"]["news"][0]["headline"] = "Updated headline"
    second = save_artifacts(
        primo_document, task="primo", root=scratch_path, metadata={}
    )

    latest = scratch_path / "latest"
    assert {path.name for path in latest.iterdir()} == {
        "primo.json",
        "metadata.json",
        "headlines.txt",
        "A.txt",
        "B.txt",
        "C.txt",
        "D.txt",
    }
    for path in second:
        name = path.name.removeprefix(f"{path.parent.name}-")
        assert (latest / name).read_bytes() == path.read_bytes()
    assert "Updated headline" not in (first[0].parent / "headlines.txt").read_text(
        encoding="utf-8"
    )


def test_mid_write_failure_removes_only_new_files(
    scratch_path, monkeypatch, primo_document
):
    original_open = Path.open
    old = scratch_path / "keep.txt"
    old.write_text("old", encoding="utf-8")

    def failing_open(path, *args, **kwargs):
        if path.name == "C.txt":
            raise OSError("simulated disk failure")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)

    with pytest.raises(OSError, match="disk failure"):
        save_artifacts(primo_document, task="primo", root=scratch_path)

    assert [p for p in scratch_path.rglob("*") if p.is_file()] == [old]
    assert not list(scratch_path.glob("*/*"))


def test_existing_partial_group_reserves_its_prefix(scratch_path, primo_document):
    moment = datetime(2026, 11, 28, 12, tzinfo=UTC)
    directory = scratch_path / "2026-11-28-12"
    previous_run = directory / "20261128T120000"
    previous_run.mkdir(parents=True)
    prior = previous_run / "C.txt"
    prior.write_bytes(b"previous output")

    paths = save_artifacts(
        primo_document, task="primo", root=scratch_path, saved_at=moment
    )

    run = directory / "20261128T120000_002"
    assert set(run.iterdir()) == set(paths)
    assert set(directory.iterdir()) == {previous_run, run}
    assert prior.read_bytes() == b"previous output"


def test_entire_set_uses_one_hour_even_if_writes_cross_boundary(
    scratch_path, monkeypatch, primo_document
):
    from src import artifacts

    calls = []

    class Clock:
        @staticmethod
        def now(zone):
            calls.append(zone)
            return datetime(
                2026, 11, 28, 12 if len(calls) == 1 else 13, 59, 59, tzinfo=UTC
            )

    monkeypatch.setattr(artifacts, "datetime", Clock)

    paths = save_artifacts(primo_document, task="primo", root=scratch_path)

    assert calls == [UTC]
    assert len(paths) == 6
    expected_run = scratch_path / "2026-11-28-12" / "20261128T125959"
    assert all(p.parent == expected_run for p in paths)
