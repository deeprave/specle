import json
import os
from pathlib import Path

import anyio
import pytest

from specle.spec_record import SpecRecordCache, StaleSpecRecord


@pytest.mark.anyio
async def test_record_loads_artifacts_lazily_and_replaces_changed_record(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "spec.md"
    await artifact.write_text("first")
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact("spec.md")).content == "first"
    assert await cache.get(tmp_path, "example") is record
    await artifact.write_text("second version")
    os.utime(str(artifact), ns=(1_000_000_000, 1_000_000_000))
    replacement = await cache.get(tmp_path, "example")
    assert replacement is not record
    with pytest.raises(StaleSpecRecord):
        await record.artifact("spec.md")
    assert (await replacement.artifact("spec.md")).content == "second version"


@pytest.mark.anyio
async def test_missing_and_empty_artifacts_are_distinct(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text("")
    record = await SpecRecordCache().get(tmp_path, "example")
    assert (await record.artifact("spec.md")).state == "missing"
    assert (await record.artifact("tasks.md")).state == "empty"


@pytest.mark.anyio
async def test_unreadable_artifact_has_a_diagnostic(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await (directory / "spec.md").mkdir(parents=True)
    record = await SpecRecordCache().get(tmp_path, "example")
    artifact = await record.artifact("spec.md")
    assert artifact.state == "unreadable" and artifact.diagnostic


@pytest.mark.anyio
@pytest.mark.parametrize("initial", ["missing", "empty", "unreadable"])
async def test_unsuccessful_artifacts_are_retried_on_same_record(
    tmp_path: Path, initial: str
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    path = directory / "spec.md"
    if initial == "empty":
        await path.write_text("")
    elif initial == "unreadable":
        await path.mkdir()
    record = await SpecRecordCache().get(tmp_path, "example")
    assert (await record.artifact("spec.md")).state == initial
    if initial == "unreadable":
        await path.rmdir()
    await path.write_text("ready")
    assert (await record.artifact("spec.md")).content == "ready"


@pytest.mark.anyio
async def test_malformed_tasks_and_estimate_are_retried(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text("- [q] invalid\n")
    await (directory / "estimate.md").write_text("invalid")
    record = await SpecRecordCache().get(tmp_path, "example")
    assert (await record.task_plan())[0].state == "malformed"
    assert (await record.estimate_size())[0].state == "malformed"
    await (directory / "tasks.md").write_text("- [x] fixed\n")
    await (directory / "estimate.md").write_text("## T-shirt size\n\nS\n")
    assert (await record.task_plan())[1] == 0
    assert (await record.estimate_size())[1] == "S"


@pytest.mark.anyio
async def test_status_is_loaded_only_on_request(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "change",
        "status": "defined",
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    await (directory / "status.json").write_text(json.dumps(status))
    record = await SpecRecordCache().get(tmp_path, "example")
    loaded, error = await record.status()
    assert error is None and loaded is not None and loaded["status"] == "defined"


@pytest.mark.anyio
async def test_malformed_status_is_retried_on_same_record(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    path = directory / "status.json"
    await path.write_text("invalid")
    record = await SpecRecordCache().get(tmp_path, "example")
    assert (await record.status())[1] is not None
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "change",
        "status": "defined",
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    await path.write_text(json.dumps(status))
    loaded, error = await record.status()
    assert error is None and loaded is not None and loaded["status"] == "defined"


@pytest.mark.anyio
async def test_building_normal_spec_uses_lazy_task_plan_for_next_action(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "change",
        "status": "building",
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    await (directory / "status.json").write_text(json.dumps(status))
    await (directory / "tasks.md").write_text("- [x] first\n- [ ] second\n")
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    assert await record.next_action("example") == "build"
    await (directory / "tasks.md").write_text("- [x] first\n- [x] second\n")
    os.utime(str(directory / "tasks.md"), ns=(1_000_000_000, 1_000_000_000))
    record = await cache.get(tmp_path, "example")
    assert await record.next_action("example") == "verify"


@pytest.mark.anyio
async def test_cached_missing_file_is_reloaded_when_created(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact("status.json")).state == "missing"
    await (directory / "status.json").write_text("new")
    fresh = await cache.get(tmp_path, "example")
    assert (await fresh.artifact("status.json")).content == "new"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("contents", "state", "unfinished"),
    [
        ("", "empty", None),
        ("# Tasks\n", "empty", None),
        ("- [x] done\n", "available", 0),
        ("- [ ] pending\n", "available", 1),
        ("- [q] invalid\n", "malformed", None),
        ("```\n- [x] text\n", "malformed", None),
    ],
)
async def test_task_plan_distinguishes_outcomes(
    tmp_path: Path, contents: str, state: str, unfinished: int | None
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text(contents)
    record = await SpecRecordCache().get(tmp_path, "example")
    artifact, remaining = await record.task_plan()
    assert (artifact.state, remaining) == (state, unfinished)


@pytest.mark.anyio
async def test_cache_expires_and_invalidates_held_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [100.0]
    monkeypatch.setattr(anyio, "current_time", lambda: now[0])
    await (anyio.Path(tmp_path) / ".specle" / "specs" / "example").mkdir(parents=True)
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    now[0] += 61
    assert await cache.get(tmp_path, "example") is not record
    with pytest.raises(StaleSpecRecord):
        await record.artifact("spec.md")


@pytest.mark.anyio
async def test_cache_evicts_least_recently_used_and_isolates_locations(
    tmp_path: Path,
) -> None:
    cache = SpecRecordCache()
    first = await cache.get(tmp_path, "one")
    archived = await cache.get(tmp_path, "one", archived=True)
    assert await cache.get(tmp_path, "one") is first
    for number in range(127):
        await cache.get(tmp_path, f"item-{number}")
    with pytest.raises(StaleSpecRecord):
        await archived.artifact("spec.md")
    await cache.invalidate(tmp_path, "one")
    with pytest.raises(StaleSpecRecord):
        await first.artifact("spec.md")


@pytest.mark.anyio
async def test_cache_separates_projects_and_invalidates_all_locations(
    tmp_path: Path,
) -> None:
    cache = SpecRecordCache()
    first = await cache.get(tmp_path / "first", "example")
    second = await cache.get(tmp_path / "second", "example")
    archived = await cache.get(tmp_path / "first", "example", archived=True)
    assert first is not second and first is not archived
    await cache.invalidate(tmp_path / "first", "example")
    with pytest.raises(StaleSpecRecord):
        await first.artifact("spec.md")
    with pytest.raises(StaleSpecRecord):
        await archived.artifact("spec.md")
    assert await cache.get(tmp_path / "second", "example") is second
    await cache.clear()
    with pytest.raises(StaleSpecRecord):
        await second.artifact("spec.md")


@pytest.mark.anyio
async def test_large_listing_reacquires_records_after_cache_eviction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.change_state import read_change_state, refresh_record, resolve_change

    root = anyio.Path(tmp_path) / ".specle" / "specs"
    status = json.dumps(
        {
            "$schema": "specle://schemas/change-status/1.0",
            "kind": "change",
            "status": "defined",
            "created_at": 1,
            "activated_at": None,
            "progress": {},
            "verification": {"status": "not-run"},
            "review": {"status": "not-run"},
            "delivery": None,
            "relationships": [],
            "dependencies": [],
        }
    )
    for number in range(129):
        directory = root / f"example-{number}"
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(status)
    snapshot = await read_change_state(tmp_path)
    assert len(snapshot.active) == 129
    record = await resolve_change(snapshot, "example-0")
    loaded, _ = await record.status()
    assert loaded is not None and loaded["status"] == "defined"
    for record in snapshot.active:
        assert ((await (await refresh_record(record)).status())[0] or {})[
            "status"
        ] == "defined"
    from specle.main import main

    monkeypatch.chdir(tmp_path)
    await main(["specs", "--json"])
    assert len(json.loads(capsys.readouterr().out)["specs"]) == 129


@pytest.mark.anyio
async def test_unreadable_artifact_does_not_discard_record(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "spec.md"
    await artifact.write_bytes(b"\xff")
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact("spec.md")).state == "unreadable"
    assert await cache.get(tmp_path, "example") is record
    await artifact.write_text("readable")
    assert (await record.artifact("spec.md")).content == "readable"


@pytest.mark.anyio
async def test_removing_loaded_artifact_invalidates_record(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "spec.md"
    await artifact.write_text("content")
    cache = SpecRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact("spec.md")).content == "content"
    await artifact.unlink()
    replacement = await cache.get(tmp_path, "example")
    assert (await replacement.artifact("spec.md")).state == "missing"
    with pytest.raises(StaleSpecRecord):
        await record.artifact("spec.md")
