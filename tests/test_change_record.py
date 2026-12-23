import json
import os
from pathlib import Path

import anyio
import pytest

from specle.change_record import ChangeRecord, ChangeRecordCache, StaleChangeRecord
from specle.paths import ArtifactName


@pytest.mark.anyio
async def test_story_is_read_relative_to_the_change_directory(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / "shared" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "story.md").write_text("A change story\n")
    record = ChangeRecord("example", Path(directory), False, root=tmp_path)

    assert (await record.artifact(ArtifactName.STORY)).content == "A change story\n"


@pytest.mark.anyio
async def test_record_refreshes_changed_artifact_without_replacing_record(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "story.md"
    await artifact.write_text("first")
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).content == "first"
    assert await cache.get(tmp_path, "example") is record
    await artifact.write_text("second version")
    assert (await record.artifact(ArtifactName.STORY)).content == "first"
    os.utime(str(artifact), ns=(1_000_000_000, 1_000_000_000))
    replacement = await cache.get(tmp_path, "example")
    assert replacement is record
    assert (await record.artifact(ArtifactName.STORY)).content == "second version"


@pytest.mark.anyio
async def test_missing_and_empty_artifacts_are_distinct(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text("")
    record = await ChangeRecordCache().get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).state == "missing"
    assert (await record.artifact(ArtifactName.TASKS)).state == "empty"


@pytest.mark.anyio
async def test_unreadable_artifact_has_a_diagnostic(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await (directory / "story.md").mkdir(parents=True)
    record = await ChangeRecordCache().get(tmp_path, "example")
    artifact = await record.artifact(ArtifactName.STORY)
    assert artifact.state == "unreadable" and artifact.diagnostic


@pytest.mark.anyio
@pytest.mark.parametrize("initial", ["missing", "empty", "unreadable"])
async def test_unsuccessful_artifacts_are_retried_on_same_record(
    tmp_path: Path, initial: str
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    path = directory / "story.md"
    if initial == "empty":
        await path.write_text("")
    elif initial == "unreadable":
        await path.mkdir()
    record = await ChangeRecordCache().get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).state == initial
    if initial == "unreadable":
        await path.rmdir()
    await path.write_text("ready")
    assert (await record.artifact(ArtifactName.STORY)).content == "ready"


@pytest.mark.anyio
async def test_malformed_tasks_and_estimate_are_retried(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text("- [q] invalid\n")
    await (directory / "estimate.md").write_text("invalid")
    record = await ChangeRecordCache().get(tmp_path, "example")
    assert (await record.task_plan())[0].state == "malformed"
    assert (await record.estimate_size())[0].state == "malformed"
    await (directory / "tasks.md").write_text("- [x] fixed\n")
    await (directory / "estimate.md").write_text("## T-shirt size\n\nS\n")
    assert (await record.task_plan())[1] == 0
    assert (await record.estimate_size())[1] == "S"


@pytest.mark.anyio
async def test_status_is_loaded_only_on_request(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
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
    record = await ChangeRecordCache().get(tmp_path, "example")
    loaded, error = await record.status()
    assert error is None and loaded is not None and loaded["status"] == "defined"


@pytest.mark.anyio
async def test_malformed_status_is_retried_on_same_record(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    path = directory / "status.json"
    await path.write_text("invalid")
    record = await ChangeRecordCache().get(tmp_path, "example")
    assert (await record.status())[1] is not None
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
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
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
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
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert await record.next_action() == "build"
    await (directory / "tasks.md").write_text("- [x] first\n- [x] second\n")
    os.utime(str(directory / "tasks.md"), ns=(1_000_000_000, 1_000_000_000))
    record = await cache.get(tmp_path, "example")
    assert await record.next_action() == "verify"


@pytest.mark.anyio
async def test_cached_missing_file_is_reloaded_when_created(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STATUS)).state == "missing"
    await (directory / "status.json").write_text("new")
    fresh = await cache.get(tmp_path, "example")
    assert fresh is record
    assert (await fresh.artifact(ArtifactName.STATUS)).content == "new"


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
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "tasks.md").write_text(contents)
    record = await ChangeRecordCache().get(tmp_path, "example")
    artifact, remaining = await record.task_plan()
    assert (artifact.state, remaining) == (state, unfinished)


@pytest.mark.anyio
async def test_cache_expires_and_invalidates_held_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [100.0]
    monkeypatch.setattr(anyio, "current_time", lambda: now[0])
    await (anyio.Path(tmp_path) / ".specle" / "changes" / "example").mkdir(parents=True)
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    now[0] += 61
    assert await cache.get(tmp_path, "example") is not record
    with pytest.raises(StaleChangeRecord):
        await record.artifact(ArtifactName.STORY)


@pytest.mark.anyio
async def test_cache_evicts_least_recently_used_and_isolates_locations(
    tmp_path: Path,
) -> None:
    cache = ChangeRecordCache()
    first = await cache.get(tmp_path, "one")
    archived = await cache.get(tmp_path, "one", archived=True)
    assert await cache.get(tmp_path, "one") is first
    for number in range(127):
        await cache.get(tmp_path, f"item-{number}")
    with pytest.raises(StaleChangeRecord):
        await archived.artifact(ArtifactName.STORY)
    await cache.invalidate(tmp_path, "one")
    with pytest.raises(StaleChangeRecord):
        await first.artifact(ArtifactName.STORY)


@pytest.mark.anyio
async def test_cache_separates_projects_and_invalidates_all_locations(
    tmp_path: Path,
) -> None:
    cache = ChangeRecordCache()
    first = await cache.get(tmp_path / "first", "example")
    second = await cache.get(tmp_path / "second", "example")
    archived = await cache.get(tmp_path / "first", "example", archived=True)
    assert first is not second and first is not archived
    await cache.invalidate(tmp_path / "first", "example")
    with pytest.raises(StaleChangeRecord):
        await first.artifact(ArtifactName.STORY)
    with pytest.raises(StaleChangeRecord):
        await archived.artifact(ArtifactName.STORY)
    assert await cache.get(tmp_path / "second", "example") is second
    await cache.clear()
    with pytest.raises(StaleChangeRecord):
        await second.artifact(ArtifactName.STORY)


@pytest.mark.anyio
async def test_large_listing_reacquires_records_after_cache_eviction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.change_state import read_change_state, refresh_record, resolve_change

    root = anyio.Path(tmp_path) / ".specle" / "changes"
    status = json.dumps(
        {
            "$schema": "specle://schemas/change-status/1.0",
            "kind": "feature",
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
    await main(["list", "--json"])
    assert len(json.loads(capsys.readouterr().out)["changes"]) == 129


@pytest.mark.anyio
async def test_unreadable_artifact_does_not_discard_record(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "story.md"
    await artifact.write_bytes(b"\xff")
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).state == "unreadable"
    assert await cache.get(tmp_path, "example") is record
    await artifact.write_text("readable")
    assert (await record.artifact(ArtifactName.STORY)).content == "readable"


@pytest.mark.anyio
async def test_removing_loaded_artifact_refreshes_only_that_artifact(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    artifact = directory / "story.md"
    await artifact.write_text("content")
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).content == "content"
    await artifact.unlink()
    replacement = await cache.get(tmp_path, "example")
    assert replacement is record
    assert (await record.artifact(ArtifactName.STORY)).state == "missing"


@pytest.mark.anyio
async def test_overlapping_lookups_share_record_and_invalidate_all_handles(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "story.md").write_text("content")
    cache = ChangeRecordCache()
    records = []

    async def lookup() -> None:
        record = await cache.get(tmp_path, "example")
        assert (await record.artifact(ArtifactName.STORY)).content == "content"
        records.append(record)

    async with anyio.create_task_group() as group:
        for _ in range(20):
            group.start_soon(lookup)
    await cache.invalidate(tmp_path, "example")
    for record in records:
        with pytest.raises(StaleChangeRecord):
            await record.artifact(ArtifactName.STORY)


@pytest.mark.anyio
async def test_overlapping_cache_operations_finish(tmp_path: Path) -> None:
    cache = ChangeRecordCache()

    async def exercise() -> None:
        await cache.get(tmp_path, "example")
        await cache.invalidate(tmp_path, "example")
        await cache.clear()

    with anyio.fail_after(5):
        async with anyio.create_task_group() as group:
            for _ in range(10):
                group.start_soon(exercise)


@pytest.mark.anyio
async def test_refresh_preserves_unaffected_artifact(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    spec = directory / "story.md"
    tasks = directory / "tasks.md"
    await spec.write_text("cached")
    await tasks.write_text("- [ ] old\n")
    os.utime(str(spec), ns=(1_000_000_000, 1_000_000_000))
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    assert (await record.artifact(ArtifactName.STORY)).content == "cached"
    assert (await record.artifact(ArtifactName.TASKS)).content == "- [ ] old\n"
    await spec.write_text("unobserved")
    os.utime(str(spec), ns=(1_000_000_000, 1_000_000_000))
    await tasks.write_text("- [x] new\n")
    os.utime(str(tasks), ns=(2_000_000_000, 2_000_000_000))
    assert await cache.get(tmp_path, "example") is record
    assert (await record.artifact(ArtifactName.STORY)).content == "cached"
    assert (await record.artifact(ArtifactName.TASKS)).content == "- [x] new\n"


@pytest.mark.anyio
async def test_invalidation_during_read_does_not_return_stale_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.change_record as record_module

    directory = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    await (directory / "story.md").write_text("content")
    cache = ChangeRecordCache()
    record = await cache.get(tmp_path, "example")
    started, resume = anyio.Event(), anyio.Event()
    original = record_module.read_regular_text

    async def delayed(path: anyio.Path) -> str:
        content = await original(path)
        started.set()
        await resume.wait()
        return content

    monkeypatch.setattr(record_module, "read_regular_text", delayed)

    async def read() -> None:
        with pytest.raises(StaleChangeRecord):
            await record.artifact(ArtifactName.STORY)

    with anyio.fail_after(5):
        async with anyio.create_task_group() as group:
            group.start_soon(read)
            await started.wait()
            await cache.invalidate(tmp_path, "example")
            resume.set()


@pytest.mark.anyio
async def test_record_reads_arbitrary_artifacts_from_invalid_named_directory(
    tmp_path: Path,
) -> None:
    directory = anyio.Path(tmp_path / ".specle" / "changes" / "-invalid-")
    await (directory / "nested").mkdir(parents=True)
    await (directory / "status.json").write_text(
        '{"kind":"feature","status":"planned"}'
    )
    await (directory / "nested" / "data.bin").write_bytes(b"\x00\xff")
    record = await ChangeRecord.for_directory(tmp_path, Path(directory))
    contents = await record.artifacts()
    assert contents["status.json"] == b'{"kind":"feature","status":"planned"}'
    assert contents["nested/data.bin"] == b"\x00\xff"
    assert (
        await record.artifact(ArtifactName.STATUS)
    ).content == '{"kind":"feature","status":"planned"}'
