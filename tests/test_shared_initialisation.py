"""Behaviour of shared control-plane initialisation."""

import json
import sys
from pathlib import Path

import anyio
import pytest

from specle.lifecycle import load_lifecycle_skills
from specle.main import main
from specle.paths import SpeclePaths


async def write_change(directory: anyio.Path, *, created: int, text: str) -> None:
    await directory.mkdir(parents=True, exist_ok=True)
    await (directory / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined", "created_at": created})
    )
    await (directory / "story.md").write_text(text)


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
@pytest.mark.parametrize("selector", ["current-change", "current-sidecars"])
async def test_shared_conversion_requires_no_selected_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str, selector: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = tmp_path / "shared"
    await write_change(local / "changes" / "work", created=1, text="Work")
    await (local / selector).write_text("work\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match=selector):
        await main([command, "--shared", str(shared)])

    assert not await anyio.Path(shared).exists()
    assert await (local / "changes" / "work" / "story.md").read_text() == "Work"
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
async def test_shared_conversion_explains_local_exclusivity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = anyio.Path(tmp_path / "project")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["migrate", "--shared", str(tmp_path / "shared")])
    assert "no other tasks" in capsys.readouterr().err


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_preflight_reports_paused_stashes_without_moving_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    for name in ("first", "second"):
        change = local / "changes" / name
        await write_change(change, created=1, text=name)
        await (change / ".paused.json").write_text(
            json.dumps({"spec": name, "stash_ref": "refs/specle/pause/" + name})
        )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit) as error:
        await main([command, "--shared", str(shared)])

    assert "first" in str(error.value) and "second" in str(error.value)
    assert await (local / "changes" / "first" / "story.md").exists()
    assert await (local / "changes" / "second" / "story.md").exists()
    assert not await (shared / "changes" / "first").exists()
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_preflight_rejects_clean_paused_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = tmp_path / "shared"
    change = local / "changes" / "work"
    await write_change(change, created=1, text="Work")
    await (change / ".paused.json").write_text(
        json.dumps({"spec": "work", "stash_ref": None})
    )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="paused change work"):
        await main([command, "--shared", str(shared)])

    assert await (change / "story.md").read_text() == "Work"
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("marker", ["invalid JSON", '{"spec":"work","stash_ref":""}'])
async def test_preflight_reports_unreadable_pause_data(
    tmp_path: Path, marker: str
) -> None:
    from specle.shared_control import preflight_shared_records

    project = anyio.Path(tmp_path / "project")
    change = project / ".specle" / "changes" / "work"
    await write_change(change, created=1, text="Work")
    await (change / ".paused.json").write_text(marker)

    issues = await preflight_shared_records(Path(project), tmp_path / "shared")

    assert len(issues) == 1 and "pause marker" in issues[0]


@pytest.mark.anyio
async def test_preflight_reports_clean_paused_change(tmp_path: Path) -> None:
    from specle.shared_control import preflight_shared_records

    project = anyio.Path(tmp_path / "project")
    change = project / ".specle" / "changes" / "work"
    await write_change(change, created=1, text="Work")
    await (change / ".paused.json").write_text(
        json.dumps({"spec": "work", "stash_ref": None})
    )

    issues = await preflight_shared_records(Path(project), tmp_path / "shared")
    assert len(issues) == 1 and "paused change work" in issues[0]


@pytest.mark.anyio
async def test_shared_preflight_reports_all_distinct_collisions_before_migration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    local = project / ".specle"
    await write_change(
        local / "changes" / "first", created=1, text="First local change"
    )
    await write_change(
        local / "archive" / "second", created=2, text="Second local change"
    )
    await write_change(local / "changes" / "free", created=3, text="Independent work")
    await write_change(
        shared / "changes" / "first", created=4, text="Different shared change"
    )
    await write_change(
        shared / "archive" / "second", created=5, text="Different archived work"
    )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit) as error:
        await main(["init", "--shared", str(shared)])

    assert "first" in str(error.value)
    assert "second" in str(error.value)
    assert (
        await (local / "changes" / "free" / "story.md").read_text()
        == "Independent work"
    )
    assert not await (shared / "changes" / "free").exists()
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_preflight_reports_auxiliary_conflicts_before_moving_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=1, text="Work")
    for relative, local_text, shared_text in (
        ("context.json", '{"local": true}', '{"shared": true}'),
        ("capability/example.md", "Local capability", "Shared capability"),
        (
            "sessions/work.json",
            '{"spec": "work", "branch": "local"}',
            '{"spec": "work", "branch": "shared", "project": "project"}',
        ),
    ):
        for root, content in ((local, local_text), (shared, shared_text)):
            file = root / relative
            await file.parent.mkdir(parents=True, exist_ok=True)
            await file.write_text(content)
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit) as error:
        await main([command, "--shared", str(shared)])

    assert all(
        name in str(error.value) for name in ("context.json", "example.md", "work.json")
    )
    assert await (local / "changes" / "work" / "story.md").read_text() == "Work"
    assert not await (shared / "changes" / "work").exists()
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_preflight_reports_duplicate_content_conflict_before_moving_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    for root in (local, shared):
        await write_change(root / "changes" / "duplicate", created=1, text="Same story")
    await (local / "changes" / "duplicate" / "notes.md").write_text("Local note")
    await (shared / "changes" / "duplicate" / "notes.md").write_text("Shared note")
    await write_change(local / "changes" / "other", created=2, text="Other work")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="notes.md"):
        await main([command, "--shared", str(shared)])

    assert await (local / "changes" / "other" / "story.md").read_text() == "Other work"
    assert not await (shared / "changes" / "other").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_preflight_reports_invalid_source_before_moving_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "wrong", created=1, text="Wrong project")
    status = local / "changes" / "wrong" / "status.json"
    value = json.loads(await status.read_text())
    value["project"] = "some-other-project"
    await status.write_text(json.dumps(value))
    await write_change(local / "changes" / "other", created=2, text="Other work")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="belongs to another project"):
        await main([command, "--shared", str(shared)])

    assert await (local / "changes" / "other" / "story.md").read_text() == "Other work"
    assert not await (shared / "changes" / "other").exists()


@pytest.mark.anyio
async def test_rename_then_retry_converts_consistent_live_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=1, text="Local work")
    await write_change(
        local / "changes" / "dependent", created=2, text="Dependent work"
    )
    dependent = local / "changes" / "dependent" / "status.json"
    status = json.loads(await dependent.read_text())
    status["dependencies"] = ["work"]
    await dependent.write_text(json.dumps(status))
    await write_change(
        shared / "changes" / "work", created=3, text="Different shared work"
    )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="work"):
        await main(["init", "--shared", str(shared)])
    await main(["rename", "work", "renamed-work"])
    await main(["migrate", "--shared", str(shared)])

    migrated = json.loads(
        await (shared / "changes" / "dependent" / "status.json").read_text()
    )
    assert migrated["dependencies"] == ["renamed-work"]
    assert (
        await (shared / "changes" / "work" / "story.md").read_text()
        == "Different shared work"
    )
    assert (
        await (shared / "changes" / "renamed-work" / "story.md").read_text()
        == "Local work"
    )


@pytest.mark.anyio
async def test_shared_preflight_rejects_duplicate_local_identities(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=1, text="Active work")
    await write_change(local / "archive" / "work", created=2, text="Archived work")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="work"):
        await main(["init", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)
    assert not await (shared / "changes" / "work").exists()


@pytest.mark.anyio
async def test_shared_preflight_recognises_same_identity_and_missing_files(
    tmp_path: Path,
) -> None:
    from specle.shared_control import preflight_shared_records

    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    local_change = project / ".specle" / "changes" / "same"
    shared_change = shared / "changes" / "same"
    await write_change(
        local_change, created=42, text="A detailed description of this same change.\n"
    )
    await write_change(
        shared_change, created=42, text="A detailed description of this same change.\n"
    )
    await (local_change / "requirements.md").write_text(
        "Recoverable missing requirements.\n"
    )

    assert await preflight_shared_records(Path(project), Path(shared)) == []


@pytest.mark.anyio
async def test_shared_preflight_reports_unreadable_and_other_collisions_together(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    local = project / ".specle"
    await write_change(local / "changes" / "broken", created=1, text="Local change")
    await write_change(
        local / "changes" / "other", created=2, text="Other local change"
    )
    await write_change(
        shared / "changes" / "other", created=3, text="Different shared work"
    )
    await (shared / "changes" / "broken").mkdir(parents=True)
    await (shared / "changes" / "broken" / "status.json").write_text("not JSON")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit) as error:
        await main(["init", "--shared", str(shared)])

    assert "broken" in str(error.value)
    assert "other" in str(error.value)
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
async def test_shared_preflight_reports_destination_file_collision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await write_change(
        project / ".specle" / "changes" / "same", created=1, text="Local work"
    )
    destination = shared / "changes" / "same"
    await destination.parent.mkdir(parents=True)
    await destination.write_text("Existing data")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit) as error:
        await main(["init", "--shared", str(shared)])

    assert "same" in str(error.value)
    assert await destination.read_text() == "Existing data"


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_shared_conversion_keeps_correct_project_status_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    source = project / ".specle" / "changes" / "work"
    await write_change(source, created=1, text="Work")
    original = '{ "project": "project", "kind": "feature", "status": "defined", "created_at": 1 }\n'
    await (source / "status.json").write_text(original)
    before = await (source / "status.json").stat()
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared)])

    target = shared / "changes" / "work" / "status.json"
    after = await target.stat()
    assert await target.read_text() == original
    assert after.st_mtime_ns == before.st_mtime_ns
    assert after.st_ino == before.st_ino


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_timestamp_failure_does_not_block_connection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    command: str,
) -> None:
    import logging

    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    source = project / ".specle" / "changes" / "work"
    await write_change(source, created=1, text="Work")
    await records._set_mtime_ns(source, 981173106123456700)

    async def fail_mtime(path: anyio.Path, mtime_ns: int) -> None:
        raise OSError("injected timestamp failure")

    monkeypatch.setattr(records, "_set_mtime_ns", fail_mtime)
    monkeypatch.chdir(Path(project))
    caplog.set_level(logging.INFO, logger=records.__name__)

    await main([command, "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)
    messages = [
        record
        for record in caplog.records
        if "injected timestamp failure" in record.message
    ]
    assert messages and all(record.levelno == logging.INFO for record in messages)


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_shared_conversion_preserves_directory_mtimes_through_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    from specle.migration_records import _set_mtime_ns

    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    source = project / ".specle" / "archive" / "past-work"
    await write_change(source, created=1, text="Past work")
    await (source / "nested").mkdir()
    await (source / "nested" / "notes.md").write_text("Notes")
    for item in (source / "nested", source):
        await _set_mtime_ns(item, 981173106123456700)
    expected = {
        name: (await (source / name).stat()).st_mtime_ns for name in (".", "nested")
    }
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared)])

    target = shared / "archive" / "past-work"
    for name, modified in expected.items():
        assert (await (target / name).stat()).st_mtime_ns == modified
    assert (
        json.loads(await (target / "status.json").read_text())["project"] == "project"
    )


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_shared_conversion_moves_active_and_archived_records_with_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "active-work", created=1, text="Active work")
    await write_change(local / "archive" / "past-work", created=2, text="Past work")
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared)])

    for collection, name in (("changes", "active-work"), ("archive", "past-work")):
        status = json.loads(
            await (shared / collection / name / "status.json").read_text()
        )
        assert status["project"] == "project"
        assert not await (local / collection / name).exists()
    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)


@pytest.mark.anyio
async def test_failed_conversion_keeps_local_authoritative_and_other_command_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "bad", created=1, text="First work")
    await write_change(local / "archive" / "good", created=2, text="Other work")
    original = records.prepare_record

    async def fail_one(
        source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
    ) -> str:
        if source.name == "bad":
            raise OSError("injected write failure")
        return await original(source, target, project=project, move=move)

    monkeypatch.setattr(records, "prepare_record", fail_one)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="incomplete.*migration"):
        await main(["init", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)
    assert await (local / "changes" / "bad" / "story.md").read_text() == "First work"
    assert not await (local / "archive" / "good").exists()
    assert await (shared / "archive" / "good" / "story.md").read_text() == "Other work"
    monkeypatch.setattr(records, "prepare_record", original)

    await main(["migrate", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)
    assert await (shared / "changes" / "bad" / "story.md").read_text() == "First work"
    assert not await (local / "archive" / "good").exists()


@pytest.mark.anyio
async def test_retry_reports_changed_destination_but_attempts_new_independent_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "bad", created=1, text="First work")
    await write_change(local / "archive" / "good", created=2, text="Other work")
    original = records.prepare_record

    async def fail_one(
        source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
    ) -> str:
        if source.name == "bad":
            raise OSError("injected write failure")
        return await original(source, target, project=project, move=move)

    monkeypatch.setattr(records, "prepare_record", fail_one)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="incomplete.*migration"):
        await main(["init", "--shared", str(shared)])
    await (shared / "archive" / "good" / "story.md").write_text("Modified shared work")
    await write_change(
        local / "changes" / "new-work", created=3, text="Independent work"
    )
    monkeypatch.setattr(records, "prepare_record", original)

    with pytest.raises(SystemExit, match="destination changed"):
        await main(["migrate", "--shared", str(shared)])

    assert (
        await (shared / "changes" / "new-work" / "story.md").read_text()
        == "Independent work"
    )
    assert (
        await (shared / "archive" / "good" / "story.md").read_text()
        == "Modified shared work"
    )
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
async def test_local_rename_after_partial_copy_reports_previous_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "bad", created=1, text="First work")
    await write_change(local / "changes" / "good", created=2, text="Other work")
    original = records.prepare_record

    async def fail_one(
        source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
    ) -> str:
        if source.name == "bad":
            raise OSError("injected write failure")
        return await original(source, target, project=project, move=False)

    monkeypatch.setattr(records, "prepare_record", fail_one)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="incomplete.*migration"):
        await main(["init", "--shared", str(shared)])
    await main(["rename", "good", "renamed-good"])
    monkeypatch.setattr(records, "prepare_record", original)

    with pytest.raises(SystemExit, match="source moved or disappeared"):
        await main(["migrate", "--shared", str(shared)])

    assert await (shared / "changes" / "good" / "story.md").read_text() == "Other work"
    assert (
        await (shared / "changes" / "renamed-good" / "story.md").read_text()
        == "Other work"
    )
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
async def test_retry_finishes_cleanup_after_connection_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "bad", created=1, text="First work")
    await write_change(local / "archive" / "good", created=2, text="Other work")
    original = records._remove_tree
    original_prepare = records.prepare_record

    async def copy_record(
        source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
    ) -> str:
        return await original_prepare(source, target, project=project, move=False)

    monkeypatch.setattr(records, "prepare_record", copy_record)

    async def fail_one(path: anyio.Path) -> None:
        if path == local / "changes" / "bad":
            raise OSError("injected cleanup failure")
        await original(path)

    monkeypatch.setattr(records, "_remove_tree", fail_one)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="cleanup is incomplete"):
        await main(["init", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)
    assert await (shared / "changes" / "bad" / "story.md").read_text() == "First work"
    assert await (local / "changes" / "bad").is_dir()
    assert not await (local / "archive" / "good").exists()
    monkeypatch.setattr(records, "_remove_tree", original)

    await main(["migrate", "--shared", str(shared)])

    assert not await (local / "changes" / "bad").exists()
    assert await (shared / "archive" / "good" / "story.md").read_text() == "Other work"


@pytest.mark.anyio
async def test_guidance_failure_before_binding_reports_state_and_can_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import importlib

    main_module = importlib.import_module("specle.main")
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=1, text="Preserved work")
    original = main_module.bootstrap_shared_guidance

    async def fail_bootstrap(*args: object, **kwargs: object) -> None:
        raise OSError("injected guidance failure")

    monkeypatch.setattr(main_module, "bootstrap_shared_guidance", fail_bootstrap)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="injected guidance failure"):
        await main(["init", "--shared", str(shared)])

    assert not await (local / "specle.dir").exists()
    assert not await (local / "changes" / "work").exists()
    assert (
        await (shared / "changes" / "work" / "story.md").read_text() == "Preserved work"
    )
    monkeypatch.setattr(main_module, "bootstrap_shared_guidance", original)

    await main(["migrate", "--shared", str(shared)])

    assert not await (local / "changes" / "work").exists()
    assert (await (local / "specle.dir").read_text()).strip() == str(shared)


@pytest.mark.anyio
async def test_shared_conversion_fills_incomplete_duplicate_before_removing_local(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    source = local / "archive" / "work"
    target = shared / "archive" / "work"
    await write_change(source, created=42, text="Identical work")
    await write_change(target, created=42, text="Identical work")
    await (source / "requirements.md").write_text("Missing from shared copy\n")
    monkeypatch.chdir(Path(project))

    await main(["migrate", "--shared", str(shared)])

    assert (
        await (target / "requirements.md").read_text() == "Missing from shared copy\n"
    )
    assert (
        json.loads(await (target / "status.json").read_text())["project"] == "project"
    )
    assert not await source.exists()


@pytest.mark.anyio
async def test_source_changed_during_final_recheck_prevents_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.migration_records as records

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await write_change(source, created=42, text="Original work")
    original = records.prepare_record
    calls = 0

    async def change_during_recheck(
        source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
    ) -> str:
        nonlocal calls
        fingerprint = await original(source, target, project=project, move=False)
        calls += 1
        if calls == 2:
            await (source / "story.md").write_text("Changed local work")
        return fingerprint

    monkeypatch.setattr(records, "prepare_record", change_during_recheck)
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="source changed"):
        await main(["init", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)
    assert await (source / "story.md").read_text() == "Changed local work"


@pytest.mark.anyio
async def test_binding_write_failure_keeps_local_control_retryable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.shared_control as control

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=1, text="Preserved")
    original = control.replace_text

    async def fail_binding(
        path: anyio.Path, contents: str, *, mode: int | None = None
    ) -> None:
        if path.name == "specle.dir":
            raise OSError("injected binding write failure")
        await original(path, contents, mode=mode)

    monkeypatch.setattr(control, "replace_text", fail_binding)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="binding write failure"):
        await main(["init", "--shared", str(shared)])
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)
    assert await (shared / "changes" / "work" / "story.md").read_text() == "Preserved"
    monkeypatch.setattr(control, "replace_text", original)

    await main(["migrate", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)


@pytest.mark.anyio
async def test_new_record_during_final_recheck_prevents_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.shared_control as control

    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await write_change(source, created=42, text="Original work")
    original = control.prepare_records
    calls = 0

    async def add_during_recheck(
        local: anyio.Path, shared: anyio.Path, *, project: str
    ) -> list[str]:
        nonlocal calls
        errors = await original(local, shared, project=project)
        calls += 1
        if calls == 2:
            await write_change(
                local / "changes" / "new-work", created=43, text="New work"
            )
        return errors

    monkeypatch.setattr(control, "prepare_records", add_during_recheck)
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="source appeared"):
        await main(["init", "--shared", str(shared)])

    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)
    assert await (local / "changes" / "new-work" / "story.md").read_text() == "New work"


@pytest.mark.anyio
async def test_unexpected_local_collection_content_is_reported_without_hiding_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_change(local / "changes" / "work", created=42, text="Valid work")
    hidden = local / "archive" / ".unfinished" / "notes.md"
    await hidden.parent.mkdir(parents=True)
    await hidden.write_text("Preserve this unfinished work\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="unfinished"):
        await main(["init", "--shared", str(shared)])

    assert await hidden.read_text() == "Preserve this unfinished work\n"
    assert await (local / "changes" / "work" / "story.md").read_text() == "Valid work"
    assert not await (shared / "changes" / "work").exists()
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
async def test_conversion_preserves_linked_collection_outside_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    external = anyio.Path(tmp_path / "external")
    shared = anyio.Path(tmp_path / "shared")
    await local.mkdir(parents=True)
    await write_change(external / "work", created=1, text="External work")
    try:
        await (local / "changes").symlink_to(external, target_is_directory=True)
    except OSError:
        pytest.skip("directory symlinks unavailable")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="link"):
        await main(["init", "--shared", str(shared)])

    assert await (external / "work" / "story.md").read_text() == "External work"
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_init_shared_creates_control_and_binds_current_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared)])

    assert (await (project / ".specle" / "specle.dir").read_text()).strip() == str(
        shared
    )
    resolved = await SpeclePaths.resolve(Path(project))
    assert resolved.root == Path(shared)
    for collection in ("changes", "archive", "capability"):
        assert await (shared / collection).is_dir()


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged Windows symlink availability varies"
)
async def test_shared_connection_creates_optional_skill_links(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    custom = project / ".agents" / "skills" / "custom" / "SKILL.md"
    await custom.parent.mkdir(parents=True)
    await custom.write_text("Project-owned skill\n")
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared), "--links"])

    link = project / ".agents" / "skills" / "status"
    assert await link.is_symlink()
    assert (
        await link.resolve()
        == await (shared / ".agents" / "skills" / "status").resolve()
    )
    assert await custom.read_text() == "Project-owned skill\n"


@pytest.mark.anyio
@pytest.mark.parametrize("command", ["init", "migrate"])
@pytest.mark.parametrize("links", [False, True])
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
async def test_convert_locally_installed_guidance_to_shared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str, links: bool
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = tmp_path / "shared"
    await project.mkdir()
    await main(["init", str(project)])
    custom = project / ".agents" / "skills" / "custom" / "SKILL.md"
    await custom.parent.mkdir(parents=True)
    await custom.write_text("Project-owned skill\n")
    reviewer = (
        project
        / ".agents"
        / "skills"
        / "indie-review"
        / "agents"
        / "review-agents.yaml"
    )
    await reviewer.write_text("project-specific reviewers\n")
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared), *(["--links"] if links else [])])

    local_skill = project / ".agents" / "skills" / "status"
    assert await local_skill.is_symlink() if links else not await local_skill.exists()
    assert await custom.read_text() == "Project-owned skill\n"
    saved_reviewer = (
        project
        / ".agents"
        / "project"
        / "indie-review"
        / "agents"
        / "review-agents.yaml"
    )
    assert await saved_reviewer.read_text() == "project-specific reviewers\n"
    assert await anyio.Path(
        shared / ".agents" / "skills" / "status" / "SKILL.md"
    ).is_file()


@pytest.mark.anyio
async def test_conversion_preflights_project_owned_skill_link_collision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = tmp_path / "shared"
    await write_change(local / "changes" / "work", created=1, text="Work")
    custom = project / ".agents" / "skills" / "status" / "SKILL.md"
    await custom.parent.mkdir(parents=True)
    await custom.write_text("Project-owned status skill\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="preserved existing skill path"):
        await main(["migrate", "--shared", str(shared), "--links"])

    assert await (local / "changes" / "work" / "story.md").read_text() == "Work"
    assert await custom.read_text() == "Project-owned status skill\n"
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
async def test_conversion_does_not_traverse_project_owned_skill_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    external = anyio.Path(tmp_path / "external")
    await project.mkdir()
    await external.mkdir()
    await (external / "work.txt").write_text("Keep this work")
    await main(["init", str(project)])
    await (project / ".agents" / "skills" / "status" / "external").symlink_to(
        external, target_is_directory=True
    )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="project-owned files"):
        await main(["migrate", "--shared", str(tmp_path / "shared"), "--links"])

    assert await (external / "work.txt").read_text() == "Keep this work"
    assert not await (project / ".specle" / "specle.dir").exists()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
@pytest.mark.parametrize("failure_point", ["managed-file", "ownership-marker"])
async def test_guidance_retirement_interruption_can_be_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure_point: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = tmp_path / "shared"
    await project.mkdir()
    await main(["init", str(project)])
    index = project / ".agents" / "skills" / "specle" / "index.json"
    marker = project / ".agents" / "skills" / "specle" / "SKILL.md"
    real_unlink = anyio.Path.unlink
    failed = False
    marker_count = 0

    async def fail_once(path: anyio.Path, *, missing_ok: bool = False) -> None:
        nonlocal failed, marker_count
        if path.name == "SKILL.md":
            marker_count += 1
        if not failed and (
            (failure_point == "managed-file" and path == index)
            or (failure_point == "ownership-marker" and marker_count == 2)
        ):
            failed = True
            raise OSError("injected retirement failure")
        await real_unlink(path, missing_ok=missing_ok)

    monkeypatch.setattr(anyio.Path, "unlink", fail_once)
    monkeypatch.chdir(Path(project))
    with pytest.raises(SystemExit, match="injected retirement failure"):
        await main(["migrate", "--shared", str(shared), "--links"])
    if failure_point == "managed-file":
        assert await marker.is_file()
    assert not await (project / ".specle" / "specle.dir").exists()

    await main(["migrate", "--shared", str(shared), "--links"])
    assert await (project / ".agents" / "skills" / "specle").is_symlink()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged Windows symlink availability varies"
)
async def test_update_refreshes_missing_managed_skill_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared), "--links"])
    link = project / ".agents" / "skills" / "status"
    await link.unlink()

    await main(["update", str(project), "--yes"])

    assert await link.is_symlink()
    assert (
        await link.resolve()
        == await (shared / ".agents" / "skills" / "status").resolve()
    )


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows junction mode")
@pytest.mark.parametrize("command", ["init", "migrate"])
async def test_shared_connection_and_update_use_windows_junctions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    project = anyio.Path(tmp_path / "project [x] & %PATH%")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))

    await main([command, "--shared", str(shared), "--links", "--user"])
    link = project / ".agents" / "skills" / "status"
    assert await link.is_junction()
    await link.unlink()
    await main(["update", str(project), "--links", "--user", "--yes"])

    assert await link.is_junction()
    assert await (shared / ".agents" / "skills" / "status" / "SKILL.md").is_file()
    await link.unlink()
    await main(["update", str(project), "--yes"])
    assert await link.is_junction()


@pytest.mark.anyio
async def test_init_shared_preserves_existing_control_plane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    existing = shared / "changes" / "existing" / "story.md"
    await project.mkdir()
    await existing.parent.mkdir(parents=True)
    await existing.write_text("Existing work\n")
    monkeypatch.chdir(Path(project))

    await main(["init", "--shared", str(shared)])
    assert await existing.read_text() == "Existing work\n"
    assert (await SpeclePaths.resolve(Path(project))).root == Path(shared)


@pytest.mark.anyio
async def test_init_shared_is_idempotent_for_the_same_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))

    await main(["init", "--shared", str(shared)])
    before = await (project / ".agents" / "AGENTS.md").read_text()
    await main(["init", "--shared", str(shared)])
    assert await (project / ".agents" / "AGENTS.md").read_text() == before


@pytest.mark.anyio
async def test_shared_guidance_is_idempotent_with_negation_in_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = tmp_path / "not-synced" / "shared"
    await project.mkdir()
    monkeypatch.chdir(Path(project))

    await main(["init", "--shared", str(shared)])
    entrypoint = project / ".agents" / "AGENTS.md"
    before = await entrypoint.read_text()
    await main(["init", "--shared", str(shared)])
    assert await entrypoint.read_text() == before


@pytest.mark.anyio
async def test_init_shared_preserves_existing_local_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    record = project / ".specle" / "changes" / "existing" / "story.md"
    await record.parent.mkdir(parents=True)
    await record.write_text("Local work\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="missing record status"):
        await main(["init", "--shared", str(tmp_path / "shared")])

    assert await record.read_text() == "Local work\n"


@pytest.mark.anyio
async def test_init_shared_preserves_existing_session_associations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    association = project / ".specle" / "sessions" / "existing.json"
    await association.parent.mkdir(parents=True)
    await association.write_text('{"spec": "existing"}\n')
    monkeypatch.chdir(Path(project))

    await main(["init", "--shared", str(tmp_path / "shared")])

    shared_association = anyio.Path(tmp_path / "shared" / "sessions" / "existing.json")
    migrated = json.loads(await shared_association.read_text())
    assert migrated["spec"] == "existing"
    assert migrated["project"] == "project"
    assert not await association.exists()


@pytest.mark.anyio
async def test_init_shared_preserves_legacy_local_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    legacy = project / ".specle" / "specs" / "existing" / "spec.md"
    await legacy.parent.mkdir(parents=True)
    await legacy.write_text("Legacy work\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="local.*records"):
        await main(["init", "--shared", str(tmp_path / "shared")])

    assert await legacy.read_text() == "Legacy work\n"


@pytest.mark.anyio
async def test_legacy_records_do_not_block_independent_record_preparation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    legacy = local / "specs" / "old" / "spec.md"
    await legacy.parent.mkdir(parents=True)
    await legacy.write_text("Legacy work\n")
    await write_change(local / "changes" / "current", created=1, text="Current work")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="legacy"):
        await main(["init", "--shared", str(shared)])

    assert (
        await (shared / "changes" / "current" / "story.md").read_text()
        == "Current work"
    )
    assert await legacy.read_text() == "Legacy work\n"
    assert (await SpeclePaths.resolve(Path(project))).root == Path(local)


@pytest.mark.anyio
async def test_init_shared_refuses_to_replace_a_different_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    binding = project / ".specle" / "specle.dir"
    original = tmp_path / "original"
    await anyio.Path(original).mkdir()
    await binding.parent.mkdir(parents=True)
    await binding.write_text(str(original) + "\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="different control binding"):
        await main(["init", "--shared", str(tmp_path / "replacement")])

    assert await binding.read_text() == str(original) + "\n"


@pytest.mark.anyio
async def test_shared_init_installs_guidance_once_and_keeps_project_overlay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shared = anyio.Path(tmp_path / "shared")
    first = anyio.Path(tmp_path / "first")
    second = anyio.Path(tmp_path / "second")
    await first.mkdir()
    await second.mkdir()
    project_guidance = first / ".agents" / "project" / "README.md"
    await project_guidance.parent.mkdir(parents=True)
    await project_guidance.write_text("Project-owned guidance\n")
    custom_skill = first / ".agents" / "skills" / "custom" / "SKILL.md"
    await custom_skill.parent.mkdir(parents=True)
    await custom_skill.write_text("Project-owned skill\n")

    monkeypatch.chdir(Path(first))
    await main(["init", "--shared", str(shared)])
    managed = shared / ".agents" / "skills" / "status" / "SKILL.md"
    initial = await managed.read_text()
    entrypoint = await (first / ".agents" / "AGENTS.md").read_text()
    assert str(shared / ".agents") in entrypoint
    assert (
        "policies" in entrypoint
        and "workflows" in entrypoint
        and "skills" in entrypoint
    )
    onboard = await (shared / ".agents" / "skills" / "onboard" / "SKILL.md").read_text()
    assert "shared control directory" in onboard.lower()
    assert await project_guidance.read_text() == "Project-owned guidance\n"
    assert await custom_skill.read_text() == "Project-owned skill\n"

    monkeypatch.chdir(Path(second))
    await main(["init", "--shared", str(shared)])
    assert await managed.read_text() == initial
    assert (
        str(shared / ".agents") in await (second / ".agents" / "AGENTS.md").read_text()
    )


@pytest.mark.anyio
async def test_shared_review_configuration_is_project_local_and_preserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shared = anyio.Path(tmp_path / "shared")
    first = anyio.Path(tmp_path / "first")
    second = anyio.Path(tmp_path / "second")
    await first.mkdir()
    await second.mkdir()
    monkeypatch.chdir(Path(first))
    await main(["init", "--shared", str(shared)])
    first_config = (
        first / ".agents" / "project" / "indie-review" / "agents" / "review-agents.yaml"
    )
    await first_config.write_text("clients: {}\n")

    monkeypatch.chdir(Path(second))
    await main(["init", "--shared", str(shared)])
    second_config = (
        second
        / ".agents"
        / "project"
        / "indie-review"
        / "agents"
        / "review-agents.yaml"
    )
    assert await second_config.is_file()
    assert await first_config.read_text() == "clients: {}\n"
    shared_skill = await (
        shared / ".agents" / "skills" / "indie-review" / "SKILL.md"
    ).read_text()
    assert ".agents/project/indie-review/" in shared_skill

    await main(["update", str(first)])
    assert await first_config.read_text() == "clients: {}\n"
    await main(["update", str(first), "--force"])
    assert await first_config.read_text() == "clients: {}\n"
    await second_config.unlink()
    await main(["update", str(second)])
    assert await second_config.is_file()


@pytest.mark.anyio
async def test_shared_review_configuration_preserves_existing_local_customisation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    original = (
        project
        / ".agents"
        / "skills"
        / "indie-review"
        / "agents"
        / "review-agents.yaml"
    )
    await original.parent.mkdir(parents=True)
    await original.write_text("custom review configuration\n")
    monkeypatch.chdir(Path(project))

    await main(["init", "--shared", str(tmp_path / "shared")])

    local_config = (
        project
        / ".agents"
        / "project"
        / "indie-review"
        / "agents"
        / "review-agents.yaml"
    )
    assert await local_config.read_text() == "custom review configuration\n"
    assert await original.read_text() == "custom review configuration\n"


@pytest.mark.anyio
async def test_shared_init_rejects_unowned_existing_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    index = shared / ".agents" / "skills" / "specle" / "index.json"
    await project.mkdir()
    await index.parent.mkdir(parents=True)
    await index.write_text('{"owner": "user"}\n')
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="shared.*guidance|managed.*skill"):
        await main(["init", "--shared", str(shared)])

    assert await index.read_text() == '{"owner": "user"}\n'
    assert (await SpeclePaths.resolve(Path(project))).root == Path(project / ".specle")


@pytest.mark.anyio
@pytest.mark.parametrize("force", [False, True])
async def test_shared_init_preserves_conflicting_user_owned_skill_without_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, force: bool
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    user_skill = shared / ".agents" / "skills" / "status" / "SKILL.md"
    await project.mkdir()
    await user_skill.parent.mkdir(parents=True)
    await user_skill.write_text("User-owned skill\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="destination already exists|user-owned"):
        await main(["init", "--shared", str(shared), *(["--force"] if force else [])])

    assert await user_skill.read_text() == "User-owned skill\n"
    assert (await SpeclePaths.resolve(Path(project))).root == Path(project / ".specle")


@pytest.mark.anyio
async def test_update_and_validate_use_shared_managed_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared)])
    managed = shared / ".agents" / "skills" / "status" / "SKILL.md"
    content = await managed.read_text()
    await managed.write_text(
        content.replace('specle_version: "1.1.0"', 'specle_version: "0.1.0"', 1)
    )

    await main(["update", str(project), "--yes"])
    assert await managed.read_text() == content
    await main(["validate", str(project)])


@pytest.mark.anyio
@pytest.mark.parametrize("options", [["--yes"], ["--force"]])
async def test_shared_update_preserves_unmanaged_conflicting_skill(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, options: list[str]
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared)])
    skill = shared / ".agents" / "skills" / "status" / "SKILL.md"
    await skill.write_text("User-owned status skill\n")

    with pytest.raises(SystemExit, match="user-owned|unmanaged"):
        await main(["update", str(project), *options])

    assert await skill.read_text() == "User-owned status skill\n"


@pytest.mark.anyio
async def test_index_recovers_shared_guidance_when_shared_index_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared)])
    index = shared / ".agents" / "skills" / "specle" / "index.json"
    await index.unlink()

    await main(["index", str(project)])

    assert await index.is_file()


@pytest.mark.anyio
async def test_shared_lifecycle_reads_installed_declarations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared)])

    skills = await load_lifecycle_skills(Path(project))
    build = next(skill for skill in skills if skill.name == "build")
    assert build.path == Path(shared / ".agents" / "skills" / "build" / "SKILL.md")


@pytest.mark.anyio
async def test_shared_update_installs_and_retires_migration_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await project.mkdir()
    monkeypatch.chdir(Path(project))
    await main(["init", "--shared", str(shared)])
    legacy = shared / "specs" / "legacy"
    await legacy.mkdir(parents=True)
    await (legacy / "spec.md").write_text("Old work\n")

    await main(["update", str(project)])

    guidance = shared / ".agents" / "skills" / "migrate-from-v1" / "SKILL.md"
    assert "Migrate version 1" in await guidance.read_text()
    await (legacy / "spec.md").unlink()
    await legacy.rmdir()
    await main(["validate", str(project)])
    assert not await guidance.exists()
