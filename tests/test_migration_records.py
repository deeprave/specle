"""Record preparation for recoverable local-to-shared migration."""

import errno
import json
import os
import sys
from pathlib import Path

import anyio
import anyio.lowlevel
import pytest


@pytest.mark.anyio
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux POSIX ACLs")
async def test_linux_default_acl_change_detected_on_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    target = shared / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Same")
    try:
        changed = await anyio.run_process(
            ["setfacl", "-m", "d:u:12345:rwx", str(source)], check=False
        )
        await anyio.run_process(["getfacl", "--version"])
    except FileNotFoundError:
        pytest.skip("POSIX ACL tools are not installed")
    if changed.returncode:
        pytest.skip("the test filesystem does not support default ACLs")

    original_rename = anyio.Path.rename

    class Interrupted(BaseException):
        pass

    async def interrupt_after_copy(
        self: anyio.Path, destination: str | Path | anyio.Path
    ) -> anyio.Path:
        if self == source:
            raise OSError(errno.EXDEV, "cross-device move")
        result = await original_rename(self, destination)
        if ".migration-" in self.name and anyio.Path(destination) == target:
            raise Interrupted()
        return result

    monkeypatch.setenv("POSIXLY_CORRECT", "1")
    monkeypatch.setattr(anyio.Path, "rename", interrupt_after_copy)
    with pytest.raises(Interrupted):
        await prepare_records(local, shared, project="project")
    monkeypatch.setattr(anyio.Path, "rename", original_rename)
    await anyio.run_process(["setfacl", "-k", str(target)])

    errors = await prepare_records(local, shared, project="project")
    assert any("destination changed" in error for error in errors)
    assert await (source / "story.md").read_text() == "Same"
    assert await (target / "story.md").read_text() == "Same"


@pytest.mark.anyio
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux POSIX ACLs")
async def test_linux_default_acl_checked_with_posixly_correct(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    for item in (source, target):
        await item.mkdir(parents=True)
        await (item / "status.json").write_text(
            '{"kind": "feature", "status": "defined", "project": "project"}'
        )
        await (item / "story.md").write_text("Same")
    try:
        changed = await anyio.run_process(
            ["setfacl", "-m", "d:u:12345:rwx", str(source)], check=False
        )
        await anyio.run_process(["getfacl", "--version"])
    except FileNotFoundError:
        pytest.skip("POSIX ACL tools are not installed")
    if changed.returncode:
        pytest.skip("the test filesystem does not support default ACLs")

    monkeypatch.setenv("POSIXLY_CORRECT", "1")
    with pytest.raises(MigrationRecordError, match="permission"):
        await prepare_record(source, target, project="project")
    assert await (source / "story.md").read_text() == "Same"
    assert await (target / "story.md").read_text() == "Same"


@pytest.mark.anyio
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux POSIX ACLs")
async def test_linux_acl_copy_and_missing_inspection_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.migration_records import (
        MigrationRecordError,
        _permission_acls,
        _snapshot,
        prepare_record,
    )

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    try:
        changed = await anyio.run_process(
            ["setfacl", "-m", "u:12345:r--", str(source / "story.md")], check=False
        )
        await anyio.run_process(["getfacl", "--version"])
    except FileNotFoundError:
        pytest.skip("POSIX ACL tools are not installed")
    if changed.returncode:
        pytest.skip("the test filesystem does not support POSIX ACLs")

    before = await _permission_acls(source, await _snapshot(source))
    original_path = os.environ.get("PATH", "")
    limited = anyio.Path(tmp_path / "limited-path")
    await limited.mkdir()
    await (limited / "ls").symlink_to("/bin/ls")
    monkeypatch.setenv("PATH", str(limited))
    with pytest.raises(MigrationRecordError, match="getfacl is required"):
        await prepare_record(source, target, project="project")
    assert await source.is_dir() and not await target.exists()

    monkeypatch.setenv("PATH", original_path)
    await prepare_record(source, target, project="project")
    assert await _permission_acls(target, await _snapshot(target)) == before


@pytest.mark.anyio
@pytest.mark.skipif(os.name == "nt", reason="POSIX touch test")
async def test_duplicate_restores_shared_and_incoming_directory_mtimes(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "archive" / "work"
    target = shared / "archive" / "work"
    for item in (source, target):
        await item.mkdir(parents=True)
        await (item / "status.json").write_text(
            '{"project":"project","kind":"feature","status":"defined"}'
        )
    await (source / "new-dir").mkdir()
    await (source / "new-dir" / "story.md").write_text("Additional work")
    await anyio.run_process(
        ["touch", "-cm", "-d", "2002-03-04T05:06:07.123456789Z", str(target)]
    )
    await anyio.run_process(
        [
            "touch",
            "-cm",
            "-d",
            "2003-04-05T06:07:08.123456789Z",
            str(source / "new-dir"),
        ]
    )
    shared_mtime = (await target.stat()).st_mtime_ns
    incoming_mtime = (await (source / "new-dir").stat()).st_mtime_ns
    status_mtime = (await (target / "status.json").stat()).st_mtime_ns

    assert await prepare_records(local, shared, project="project") == []
    assert (await target.stat()).st_mtime_ns == shared_mtime
    assert (await (target / "new-dir").stat()).st_mtime_ns == incoming_mtime
    assert (await (target / "status.json").stat()).st_mtime_ns == status_mtime


@pytest.mark.anyio
async def test_mtime_rounding_is_informational(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    import specle.migration_records as records

    item = anyio.Path(tmp_path / "record")
    await item.mkdir()

    async def rounded(path: anyio.Path, mtime_ns: int) -> None:
        pass

    monkeypatch.setattr(records, "_set_mtime_ns", rounded)
    caplog.set_level(logging.INFO, logger=records.__name__)
    await records._restore_mtime(item, 981173106123456700)

    messages = [record for record in caplog.records if "rounded" in record.message]
    assert messages and all(record.levelno == logging.INFO for record in messages)


@pytest.mark.anyio
async def test_mtime_restore_does_not_follow_symlinks(tmp_path: Path) -> None:
    from specle.migration_records import _restore_mtime

    target = anyio.Path(tmp_path / "target")
    link = anyio.Path(tmp_path / "link")
    await target.write_text("Keep")
    try:
        await link.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is unavailable")
    before = (await target.stat()).st_mtime_ns

    await _restore_mtime(link, 981173106123456700)

    assert (await target.stat()).st_mtime_ns == before


@pytest.mark.anyio
async def test_mtime_capture_failure_is_informational(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    import specle.migration_records as records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text('{"kind":"feature","status":"defined"}')
    original_stat = anyio.Path.stat
    failed = False

    async def fail_once(
        self: anyio.Path, *, follow_symlinks: bool = True
    ) -> os.stat_result:
        nonlocal failed
        if self == source and not failed:
            failed = True
            raise OSError("cannot read timestamp")
        return await original_stat(self, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(anyio.Path, "stat", fail_once)
    caplog.set_level(logging.INFO, logger=records.__name__)

    assert await records.prepare_records(local, shared, project="project") == []
    messages = [
        record for record in caplog.records if "cannot read timestamp" in record.message
    ]
    assert messages and all(record.levelno == logging.INFO for record in messages)


@pytest.mark.anyio
async def test_mtime_restore_failure_is_informational(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    import specle.migration_records as records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text('{"kind":"feature","status":"defined"}')

    async def fail_mtime(path: anyio.Path, mtime_ns: int) -> None:
        raise OSError("timestamp unavailable")

    monkeypatch.setattr(records, "_set_mtime_ns", fail_mtime)
    caplog.set_level(logging.INFO, logger=records.__name__)
    assert await records.prepare_records(local, shared, project="project") == []
    assert await records.verify_prepared(local, shared) == []
    messages = [
        record for record in caplog.records if "timestamp unavailable" in record.message
    ]
    assert messages and all(record.levelno == logging.INFO for record in messages)


@pytest.mark.anyio
@pytest.mark.parametrize("cross_filesystem", [False, True])
async def test_migration_restores_directory_mtimes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cross_filesystem: bool
) -> None:
    from specle.migration_records import _set_mtime_ns, prepare_records, verify_prepared

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    target = shared / "changes" / "work"
    nested = source / "nested" / "deep"
    await nested.mkdir(parents=True)
    await (source / "status.json").write_text('{"kind":"feature","status":"defined"}')
    await (nested / "story.md").write_text("Work")
    for item in (nested, nested.parent, source):
        await _set_mtime_ns(item, 981173106123456700)
    expected = {
        name: (await (source / name).stat()).st_mtime_ns
        for name in (".", "nested", "nested/deep")
    }
    original_rename = anyio.Path.rename

    async def cross_device(
        self: anyio.Path, destination: str | Path | anyio.Path
    ) -> anyio.Path:
        if cross_filesystem and self == source:
            raise OSError(errno.EXDEV, "cross-device move")
        return await original_rename(self, destination)

    monkeypatch.setattr(anyio.Path, "rename", cross_device)
    assert await prepare_records(local, shared, project="project") == []
    assert await verify_prepared(local, shared) == []
    for name, modified in expected.items():
        assert (await (target / name).stat()).st_mtime_ns == modified


@pytest.mark.anyio
@pytest.mark.parametrize("move", [False, True])
async def test_correct_project_status_is_not_rewritten(
    tmp_path: Path, move: bool
) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    original = '{ "project": "project", "kind": "feature", "status": "defined" }\n'
    await (source / "status.json").write_text(original)
    original_stat = await (source / "status.json").stat()
    modified = original_stat.st_mtime_ns

    await prepare_record(source, target, project="project", move=move)

    assert await (target / "status.json").read_text() == original
    assert (await (target / "status.json").stat()).st_mtime_ns == modified
    if move:
        assert (await (target / "status.json").stat()).st_ino == original_stat.st_ino


@pytest.mark.anyio
async def test_windows_acl_queries_split_long_batches(tmp_path: Path) -> None:
    from specle.migration_records import _windows_acl_batches

    names = [f"{'x' * 180}-{number}" for number in range(80)]
    batches = _windows_acl_batches(anyio.Path(tmp_path), names)
    assert len(batches) > 1
    assert all(len(script.encode("utf-16-le")) * 4 // 3 <= 26000 for script in batches)
    assert all(any(name in script for script in batches) for name in names)


@pytest.mark.anyio
async def test_shared_auxiliary_lock_released_after_cancellation(
    tmp_path: Path,
) -> None:
    from specle.migration_records import _shared_auxiliary_lock

    shared = anyio.Path(tmp_path / "shared")
    with anyio.CancelScope() as scope:
        async with _shared_auxiliary_lock(shared, "context.json"):
            scope.cancel()
            await anyio.lowlevel.checkpoint()
    with anyio.fail_after(1):
        async with _shared_auxiliary_lock(shared, "context.json"):
            pass


@pytest.mark.anyio
@pytest.mark.parametrize("failure_point", ["status", "checkpoint"])
async def test_same_filesystem_move_resumes_after_interruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure_point: str
) -> None:
    import specle.migration_records as records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    target = shared / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Keep this work")
    if os.name != "nt":
        await anyio.run_process(
            ["touch", "-cm", "-d", "2001-02-03T04:05:06.123456789Z", str(source)]
        )
    directory_mtime = (await source.stat()).st_mtime_ns
    inode = (await source.stat()).st_ino
    original = records.replace_text
    original_status = records._replace_status
    failed = False

    async def fail_status(
        path: anyio.Path, contents: str, *, mode: int | None = None
    ) -> None:
        nonlocal failed
        if not failed and (
            failure_point == "checkpoint"
            and path == local / ".shared-migration.json"
            and await target.exists()
            and json.loads(await (target / "status.json").read_text()).get("project")
            == "project"
        ):
            failed = True
            raise OSError("interrupted after move")
        await original(path, contents, mode=mode)

    async def fail_status_update(path: anyio.Path, contents: str, *, mode: int) -> None:
        if failure_point == "status":
            raise OSError("interrupted after move")
        await original_status(path, contents, mode=mode)

    monkeypatch.setattr(records, "replace_text", fail_status)
    monkeypatch.setattr(records, "_replace_status", fail_status_update)
    errors = await records.prepare_records(local, shared, project="project")
    assert errors and "interrupted" in errors[0]
    assert not await source.exists()
    assert await (target / "story.md").read_text() == "Keep this work"
    assert (await target.stat()).st_ino == inode

    monkeypatch.setattr(records, "replace_text", original)
    monkeypatch.setattr(records, "_replace_status", original_status)
    assert await records.prepare_records(local, shared, project="project") == []
    assert await records.verify_prepared(local, shared) == []
    assert (await target.stat()).st_mtime_ns == directory_mtime
    assert (
        json.loads(await (target / "status.json").read_text())["project"] == "project"
    )


@pytest.mark.anyio
@pytest.mark.parametrize("changed", [False, True])
@pytest.mark.parametrize("legacy_times", [False, True])
async def test_retry_after_completed_cross_filesystem_copy_before_checkpoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, changed: bool, legacy_times: bool
) -> None:
    from specle.migration_records import _set_mtime_ns, prepare_records, verify_prepared

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    target = shared / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Preserved work")
    if sys.platform == "darwin":
        await anyio.run_process(
            ["/bin/chmod", "+a", "everyone allow readattr", str(source / "story.md")]
        )
    await _set_mtime_ns(source, 981173106123456700)
    original_mtime = (await source.stat()).st_mtime_ns
    original_rename = anyio.Path.rename

    class Interrupted(BaseException):
        pass

    async def interrupt_after_copy(
        self: anyio.Path, destination: str | Path | anyio.Path
    ) -> anyio.Path:
        if self == source:
            raise OSError(errno.EXDEV, "cross-device move")
        result = await original_rename(self, destination)
        if ".migration-" in self.name and anyio.Path(destination) == target:
            raise Interrupted()
        return result

    monkeypatch.setattr(anyio.Path, "rename", interrupt_after_copy)
    with pytest.raises(Interrupted):
        await prepare_records(local, shared, project="project")
    assert await source.is_dir() and await target.is_dir()
    if legacy_times:
        journal = local / ".shared-migration.json"
        state = json.loads(await journal.read_text())
        state.pop("mtimes", None)
        await journal.write_text(json.dumps(state))
        await _set_mtime_ns(target, 1015218367123456700)

    monkeypatch.setattr(anyio.Path, "rename", original_rename)
    if changed:
        await (target / "story.md").write_text("Shared edit")
        errors = await prepare_records(local, shared, project="project")
        assert any("destination changed" in error for error in errors)
        assert await (source / "story.md").read_text() == "Preserved work"
        assert await (target / "story.md").read_text() == "Shared edit"
        return
    assert await prepare_records(local, shared, project="project") == []
    assert await verify_prepared(local, shared) == []
    assert await (target / "story.md").read_text() == "Preserved work"
    assert (await target.stat()).st_mtime_ns == original_mtime


@pytest.mark.anyio
@pytest.mark.parametrize("error_code", [errno.EXDEV, errno.ENOTSUP])
async def test_cross_filesystem_move_falls_back_to_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error_code: int
) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    rename = anyio.Path.rename

    async def cross_device(
        self: anyio.Path, destination: str | Path | anyio.Path
    ) -> anyio.Path:
        if self == source:
            raise OSError(error_code, "move unsupported")
        return await rename(self, destination)

    monkeypatch.setattr(anyio.Path, "rename", cross_device)
    await prepare_record(source, target, project="project", move=True)
    assert await (source / "story.md").read_text() == "Work"
    assert await (target / "story.md").read_text() == "Work"


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows access-control lists")
async def test_windows_duplicate_acl_mismatch_is_reported(tmp_path: Path) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    for item in (source, target):
        await item.mkdir(parents=True)
        await (item / "status.json").write_text(
            '{"kind": "feature", "status": "defined", "project": "project"}'
        )
        await (item / "story.md").write_text("Same")
    await anyio.run_process(
        ["icacls.exe", str(source / "story.md"), "/grant", "*S-1-1-0:(R)"]
    )

    with pytest.raises(MigrationRecordError, match="permission"):
        await prepare_record(source, target, project="project")

    assert await (source / "story.md").read_text() == "Same"
    assert await (target / "story.md").read_text() == "Same"


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows access-control lists")
@pytest.mark.parametrize("move", [False, True])
@pytest.mark.parametrize("different_parent", [False, True])
async def test_windows_preserves_access_control_entries(
    tmp_path: Path, move: bool, different_parent: bool
) -> None:
    from specle.migration_records import (
        MigrationRecordError,
        _permission_acls,
        _snapshot,
        prepare_record,
    )

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.parent.mkdir(parents=True)
    if different_parent:
        await anyio.run_process(
            ["icacls.exe", str(source.parent), "/grant", "*S-1-1-0:(OI)(CI)(R)"]
        )
    await source.mkdir()
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    await (source / "naïve [x] &.md").write_text("Unicode")
    for item in (
        source,
        source / "status.json",
        source / "story.md",
        source / "naïve [x] &.md",
    ):
        await anyio.run_process(["icacls.exe", str(item), "/grant", "*S-1-1-0:(R)"])
    before = await _permission_acls(source, await _snapshot(source))

    if different_parent and not move:
        # Windows recomputes inherited entries under the different parent.
        # Preserve the source and report the mismatch instead of losing them.
        with pytest.raises(MigrationRecordError, match="permission"):
            await prepare_record(source, target, project="project", move=False)
        assert await (source / "story.md").read_text() == "Work"
        assert not await target.exists()
        return

    await prepare_record(source, target, project="project", move=True)

    assert await _permission_acls(target, await _snapshot(target)) == before


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_copy_preserves_access_group_when_permitted(tmp_path: Path) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    groups = await anyio.run_process(["/usr/bin/id", "-G"])
    current = (await (source / "story.md").stat()).st_gid
    alternatives = [
        int(group) for group in groups.stdout.split() if int(group) != current
    ]
    if not alternatives:
        pytest.skip("no alternate group is available")
    changed = await anyio.run_process(
        ["/usr/bin/chgrp", str(alternatives[0]), str(source / "story.md")], check=False
    )
    if changed.returncode:
        pytest.skip("changing to an alternate group is not permitted")

    await prepare_record(source, target, project="project")

    assert (await (target / "story.md").stat()).st_gid == alternatives[0]


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
@pytest.mark.parametrize("move", [False, True])
async def test_symlink_access_control_is_preserved_or_reported(
    tmp_path: Path, move: bool
) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    await (source / "link.md").symlink_to("story.md")
    await anyio.run_process(
        ["/bin/chmod", "-h", "+a", "everyone allow readattr", str(source / "link.md")]
    )
    before = await anyio.run_process(["/bin/ls", "-lden", str(source / "link.md")])

    if not move:
        with pytest.raises(MigrationRecordError, match="permission"):
            await prepare_record(source, target, project="project")
        assert await (source / "link.md").is_symlink()
        assert not await target.exists()
        return

    await prepare_record(source, target, project="project", move=True)

    copied = await anyio.run_process(["/bin/ls", "-lden", str(target / "link.md")])
    assert before.stdout.splitlines()[1:] == copied.stdout.splitlines()[1:]


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_copy_preserves_macos_file_flags(tmp_path: Path) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    await anyio.run_process(["/usr/bin/chflags", "nodump", str(source / "story.md")])
    before = getattr(await (source / "story.md").stat(), "st_flags", None)

    await prepare_record(source, target, project="project")

    assert before is not None and before != 0
    assert getattr(await (target / "story.md").stat(), "st_flags", None) == before


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_auxiliary_copy_preserves_access_control(tmp_path: Path) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "capability" / "example.md"
    await source.parent.mkdir(parents=True)
    await source.write_text("Capability")
    await anyio.run_process(
        ["/bin/chmod", "+a", "everyone allow readattr", str(source)]
    )
    before = await anyio.run_process(["/bin/ls", "-lde", str(source)])

    assert await prepare_records(local, shared, project="project") == []

    copied = await anyio.run_process(
        ["/bin/ls", "-lde", str(shared / "capability" / "example.md")]
    )
    assert before.stdout.splitlines()[1:] == copied.stdout.splitlines()[1:]


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_move_preserves_status_access_control(tmp_path: Path) -> None:
    from specle.migration_records import prepare_records, verify_prepared

    local = anyio.Path(tmp_path / "local")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    target = shared / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "status.json").chmod(0o440)
    await anyio.run_process(
        ["/bin/chmod", "+a", "everyone allow readattr", str(source / "status.json")]
    )
    original = await anyio.run_process(["/bin/ls", "-lde", str(source / "status.json")])

    assert await prepare_records(local, shared, project="project") == []
    assert await verify_prepared(local, shared) == []
    moved = await anyio.run_process(["/bin/ls", "-lde", str(target / "status.json")])
    assert original.stdout.splitlines()[1:] == moved.stdout.splitlines()[1:]
    assert (await (target / "status.json").stat()).st_mode & 0o7777 == 0o440


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_duplicate_access_control_difference_is_reported(tmp_path: Path) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    for directory in (source, target):
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "defined", "project": "project"})
        )
        await (directory / "story.md").write_text("Same")
    await anyio.run_process(
        ["/bin/chmod", "+a", "everyone allow readattr", str(source / "story.md")]
    )

    with pytest.raises(MigrationRecordError, match="permission"):
        await prepare_record(source, target, project="project")

    assert await (source / "story.md").read_text() == "Same"
    assert await (target / "story.md").read_text() == "Same"


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "darwin", reason="macOS ACLs")
async def test_copy_preserves_access_control_entries(tmp_path: Path) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    for item in (source, source / "status.json", source / "story.md"):
        await anyio.run_process(
            ["/bin/chmod", "+a", "everyone allow readattr", str(item)]
        )

    await prepare_record(source, target, project="project")

    for original, copied in (
        (source, target),
        (source / "status.json", target / "status.json"),
        (source / "story.md", target / "story.md"),
    ):
        left = await anyio.run_process(["/bin/ls", "-lde", str(original)])
        right = await anyio.run_process(["/bin/ls", "-lde", str(copied)])
        assert left.stdout.splitlines()[1:] == right.stdout.splitlines()[1:]


@pytest.mark.anyio
@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
async def test_duplicate_permissions_are_not_silently_discarded(tmp_path: Path) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    for directory in (source, target):
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "defined", "project": "project"})
        )
        await (directory / "story.md").write_text("Same content")
    await (source / "story.md").chmod(0o751)
    await (target / "story.md").chmod(0o750)

    with pytest.raises(MigrationRecordError, match="permission"):
        await prepare_record(source, target, project="project")

    assert (await (source / "story.md").stat()).st_mode & 0o7777 == 0o751
    assert (await (target / "story.md").stat()).st_mode & 0o7777 == 0o750


@pytest.mark.anyio
@pytest.mark.skipif(os.name == "nt", reason="POSIX special permission bits")
async def test_copy_preserves_special_permission_bits(tmp_path: Path) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "work")
    target = anyio.Path(tmp_path / "shared" / "work")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        '{"kind": "feature", "status": "defined"}'
    )
    await (source / "story.md").write_text("Work")
    await source.chmod(0o1700)
    await (source / "story.md").chmod(0o4750)

    await prepare_record(source, target, project="project")

    assert (await target.stat()).st_mode & 0o7777 == 0o1700
    assert (await (target / "story.md").stat()).st_mode & 0o7777 == 0o4750


@pytest.mark.anyio
async def test_prepare_record_retains_source_and_includes_ignored_content(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "sample")
    target = anyio.Path(tmp_path / "shared" / "sample")
    await source.mkdir(parents=True)
    await source.chmod(0o700)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (source / "story.md").write_text("My work\n")
    await (source / ".reservation.json").write_text('{"spec": "sample"}\n')
    await (source / "story.md").chmod(0o750)

    await prepare_record(source, target, project="project")

    assert await (source / "story.md").read_text() == "My work\n"
    assert await (target / ".reservation.json").read_text() == '{"spec": "sample"}\n'
    assert (
        json.loads(await (target / "status.json").read_text())["project"] == "project"
    )
    assert "project" not in json.loads(await (source / "status.json").read_text())
    if os.name != "nt":
        assert (await target.stat()).st_mode & 0o777 == 0o700
        assert (await (target / "story.md").stat()).st_mode & 0o777 == 0o750


@pytest.mark.anyio
async def test_prepare_record_fills_missing_duplicate_content_without_replacing_changes(
    tmp_path: Path,
) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "sample")
    target = anyio.Path(tmp_path / "shared" / "sample")
    await source.mkdir(parents=True)
    await target.mkdir(parents=True)
    status = json.dumps({"kind": "feature", "status": "defined", "project": "project"})
    for directory in (source, target):
        await (directory / "status.json").write_text(status)
        await (directory / "story.md").write_text("Identical\n")
    await (source / "requirements.md").write_text("Missing at destination\n")
    await prepare_record(source, target, project="project")
    assert await (target / "requirements.md").read_text() == "Missing at destination\n"

    await (target / "story.md").write_text("Independently changed\n")
    with pytest.raises(MigrationRecordError, match="changed|differs"):
        await prepare_record(source, target, project="project")
    assert await (target / "story.md").read_text() == "Independently changed\n"
    assert await (source / "story.md").read_text() == "Identical\n"


@pytest.mark.anyio
async def test_prepare_record_adds_missing_project_to_identical_shared_status(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "sample")
    target = anyio.Path(tmp_path / "shared" / "sample")
    for directory in (source, target):
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "defined"})
        )
        await (directory / "story.md").write_text("Same work\n")

    await prepare_record(source, target, project="project")

    assert (
        json.loads(await (target / "status.json").read_text())["project"] == "project"
    )
    assert "project" not in json.loads(await (source / "status.json").read_text())


@pytest.mark.anyio
async def test_prepare_record_preserves_symlinks(tmp_path: Path) -> None:
    from specle.migration_records import prepare_record

    source = anyio.Path(tmp_path / "local" / "sample")
    target = anyio.Path(tmp_path / "shared" / "sample")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (source / "document.md").write_text("Contents\n")
    try:
        await (source / "link.md").symlink_to("document.md")
    except OSError:
        pytest.skip("symbolic links unavailable")

    await prepare_record(source, target, project="project")

    assert await (target / "link.md").is_symlink()
    assert str(await (target / "link.md").readlink()) == "document.md"
    assert await (target / "link.md").read_text() == "Contents\n"


@pytest.mark.anyio
async def test_prepare_record_rejects_conflicting_ownership(tmp_path: Path) -> None:
    from specle.migration_records import MigrationRecordError, prepare_record

    source = anyio.Path(tmp_path / "local" / "sample")
    target = anyio.Path(tmp_path / "shared" / "sample")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined", "project": "other"})
    )

    with pytest.raises(MigrationRecordError, match="another project"):
        await prepare_record(source, target, project="project")

    assert json.loads(await (source / "status.json").read_text())["project"] == "other"


@pytest.mark.anyio
async def test_prepare_records_attempts_independent_records_after_failure(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    bad = local / "changes" / "bad"
    good = local / "archive" / "good"
    await bad.mkdir(parents=True)
    await (bad / "status.json").write_text("broken")
    await good.mkdir(parents=True)
    await (good / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "complete"})
    )
    await (good / "story.md").write_text("Preserve me\n")

    errors = await prepare_records(local, shared, project="project")

    assert any("bad" in error for error in errors)
    assert (
        await (shared / "archive" / "good" / "story.md").read_text() == "Preserve me\n"
    )
    assert not await good.exists()
    assert not await (local / "specle.dir").exists()


@pytest.mark.anyio
async def test_retry_detects_changed_shared_record_without_overwriting(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (source / "story.md").write_text("Local work\n")
    assert await prepare_records(local, shared, project="project") == []
    destination = shared / "changes" / "work" / "story.md"
    await destination.write_text("Changed shared work\n")

    errors = await prepare_records(local, shared, project="project")

    assert any("destination changed" in error for error in errors)
    assert await destination.read_text() == "Changed shared work\n"
    assert not await source.exists()


@pytest.mark.anyio
async def test_prepare_records_preserves_session_context_and_capability(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (source / "story.md").write_text("Work\n")
    await (local / "sessions").mkdir()
    await (local / "sessions" / "work.json").write_text(
        json.dumps(
            {
                "spec": "work",
                "session_id": "stable",
                "worktree": "/project",
                "branch": "feature",
            }
        )
    )
    await (local / "context.json").write_text('{"todos": []}\n')
    await (local / "capability").mkdir()
    await (local / "capability" / "feature.md").write_text("# Local capability\n")

    assert await prepare_records(local, shared, project="project") == []

    session = json.loads(await (shared / "sessions" / "work.json").read_text())
    assert (session["project"], session["session_id"]) == ("project", "stable")
    assert await (shared / "context.json").read_text() == '{"todos": []}\n'
    assert (
        await (shared / "capability" / "feature.md").read_text()
        == "# Local capability\n"
    )
    assert await (local / "sessions" / "work.json").is_file()
    assert await (shared / "sessions" / ".lock").is_file()
    assert await (shared / "context.lock").is_file()
    assert await (shared / "capability" / ".lock").is_file()
    assert not await (local / "sessions" / ".lock").exists()
    assert not await (local / "context.lock").exists()
    assert not await (local / "capability" / ".lock").exists()


@pytest.mark.anyio
async def test_cleanup_requires_binding_and_verifies_destination_before_removing_local(
    tmp_path: Path,
) -> None:
    from specle.migration_records import cleanup_records, prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (source / "story.md").write_text("Local work\n")
    duplicate = shared / "changes" / "work"
    await duplicate.mkdir(parents=True)
    await (duplicate / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined", "project": "project"})
    )
    await (duplicate / "story.md").write_text("Local work\n")
    assert await prepare_records(local, shared, project="project") == []

    assert await cleanup_records(local, shared)
    assert await source.is_dir()
    await (local / "specle.dir").write_text(str(shared) + "\n")
    await (shared / "changes" / "work" / "story.md").write_text("Changed\n")
    assert await cleanup_records(local, shared)
    assert await source.is_dir()

    await (shared / "changes" / "work" / "story.md").write_text("Local work\n")
    assert await cleanup_records(local, shared) == []
    assert (
        await (shared / "changes" / "work" / "story.md").read_text() == "Local work\n"
    )
    assert not await source.exists()


@pytest.mark.anyio
async def test_abandoned_staging_is_reported_while_other_records_are_prepared(
    tmp_path: Path,
) -> None:
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    abandoned = shared / "archive" / ".old.migration-abandoned" / "partial"
    await abandoned.parent.mkdir(parents=True)
    await abandoned.write_text("Unverified data")

    errors = await prepare_records(local, shared, project="project")

    assert any("abandoned" in error for error in errors)
    assert await abandoned.read_text() == "Unverified data"
    assert await (shared / "changes" / "work" / "status.json").is_file()
    assert not await source.exists()


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows junction protection")
async def test_migration_preserves_external_junction_target(tmp_path: Path) -> None:
    from specle.managed_links import _create_link
    from specle.migration_records import prepare_records

    local = anyio.Path(tmp_path / "project" / ".specle")
    shared = anyio.Path(tmp_path / "shared")
    source = local / "changes" / "work"
    external = anyio.Path(tmp_path / "external")
    await source.mkdir(parents=True)
    await (source / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await external.mkdir()
    await (external / "valuable.txt").write_text("Keep me")
    await _create_link(source / "junction", str(external), mode="user")

    errors = await prepare_records(local, shared, project="project")

    assert any("junction" in error for error in errors)
    assert await (external / "valuable.txt").read_text() == "Keep me"
    assert await (source / "junction").is_junction()
