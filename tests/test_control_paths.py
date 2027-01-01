import json
import sys
from pathlib import Path

import anyio
import pytest

from specle.change_record import ChangeRecord
from specle.collection_locks import locked_update_file
from specle.file_writing import update_locked_text
from specle.paths import SpeclePaths


@pytest.mark.anyio
async def test_binding_resolves_shared_records_and_local_selectors(
    tmp_path: Path,
) -> None:
    workspace = anyio.Path(tmp_path / "project")
    await (workspace / ".specle").mkdir(parents=True)
    await anyio.Path(tmp_path / "control").mkdir()
    await (workspace / ".specle" / "specle.dir").write_text("../control\n")

    paths = await SpeclePaths.resolve(Path(workspace))

    assert paths.changes == tmp_path / "control" / "changes"
    assert paths.context == tmp_path / "control" / "context.json"
    assert paths.current_change == tmp_path / "project" / ".specle" / "current-change"


@pytest.mark.anyio
async def test_linked_worktree_inherits_main_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    root = tmp_path / "repo"
    await anyio.Path(root).mkdir()
    await anyio.run_process(["git", "init", "-q", str(root)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "initial",
        ]
    )
    await (anyio.Path(root) / ".specle").mkdir()
    await anyio.Path(tmp_path / "shared").mkdir()
    await (anyio.Path(root) / ".specle" / "specle.dir").write_text("../shared\n")
    worktree = tmp_path / "worktree"
    await anyio.run_process(
        ["git", "-C", str(root), "worktree", "add", "-q", "-b", "other", str(worktree)]
    )

    paths = await SpeclePaths.resolve(worktree)

    assert paths.changes == tmp_path / "shared" / "changes"
    assert paths.current_sidecars == worktree / ".specle" / "current-sidecars"

    await (anyio.Path(root) / ".specle" / "specle.dir").unlink()
    unbound = await SpeclePaths.resolve(worktree)
    assert unbound.root == root / ".specle"


@pytest.mark.anyio
async def test_separate_git_directory_uses_main_checkout_and_explicit_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    main_worktree = tmp_path / "main-checkout"
    git_directory = tmp_path / "git-storage"
    await anyio.run_process(
        [
            "git",
            "init",
            "-q",
            "--separate-git-dir",
            str(git_directory),
            str(main_worktree),
        ]
    )
    await anyio.run_process(
        [
            "git",
            "-C",
            str(main_worktree),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "initial",
        ]
    )
    linked = tmp_path / "linked"
    await (anyio.Path(main_worktree) / ".specle").mkdir()
    await anyio.run_process(
        [
            "git",
            "-C",
            str(main_worktree),
            "worktree",
            "add",
            "-q",
            "-b",
            "other",
            str(linked),
        ]
    )
    await (anyio.Path(linked) / ".specle").mkdir()
    await (anyio.Path(linked) / ".specle" / "specle.dir").write_text(
        str(main_worktree / ".specle")
    )

    assert (await SpeclePaths.resolve(main_worktree)).root == main_worktree / ".specle"
    assert (await SpeclePaths.resolve(linked)).root == main_worktree / ".specle"


@pytest.mark.anyio
async def test_absolute_binding_may_use_a_symlink(tmp_path: Path) -> None:
    workspace = anyio.Path(tmp_path / "project")
    await (workspace / ".specle").mkdir(parents=True)
    control = anyio.Path(tmp_path / "named-control")
    await control.mkdir()
    alias = anyio.Path(tmp_path / "alias")
    try:
        await alias.symlink_to(control, target_is_directory=True)
    except OSError:
        pytest.skip("symbolic links are unavailable to this test process")
    await (workspace / ".specle" / "specle.dir").write_text(str(alias))

    paths = await SpeclePaths.resolve(Path(workspace))

    assert paths.root == Path(control)


@pytest.mark.anyio
async def test_unbound_non_git_project_uses_local_specle(tmp_path: Path) -> None:
    paths = await SpeclePaths.resolve(tmp_path)

    assert paths.root == tmp_path / ".specle"


@pytest.mark.anyio
async def test_empty_binding_uses_default_control_directory(tmp_path: Path) -> None:
    local = anyio.Path(tmp_path / ".specle")
    await local.mkdir()
    await (local / "specle.dir").write_text(" \n")
    assert (await SpeclePaths.resolve(tmp_path)).root == tmp_path / ".specle"


@pytest.mark.anyio
async def test_ignore_update_waits_and_preserves_locked_edit(tmp_path: Path) -> None:
    target = anyio.Path(tmp_path / ".gitignore")
    await target.write_text("existing\n")
    started = anyio.Event()
    finished = anyio.Event()

    async def update() -> None:
        started.set()
        await update_locked_text(target, lambda text: "managed\n" + text)
        finished.set()

    async with anyio.create_task_group() as group:
        async with locked_update_file(Path(target)) as handle:
            group.start_soon(update)
            await started.wait()
            await anyio.sleep(0.1)
            assert not finished.is_set()
            await handle.seek(0, 2)
            await handle.write(b"user-rule\n")
            await handle.flush()
        await finished.wait()
    assert await target.read_text() == "managed\nexisting\nuser-rule\n"


@pytest.mark.anyio
async def test_duplicate_diagnostic_reports_shared_locations(tmp_path: Path) -> None:
    from specle.project_registry import register_project

    workspace = anyio.Path(tmp_path / "workspace")
    local = workspace / ".specle"
    control = anyio.Path(tmp_path / "shared")
    await local.mkdir(parents=True)
    await (local / "specle.dir").write_text(str(control))
    for collection in ("changes", "archive"):
        record = control / collection / "example"
        await record.mkdir(parents=True)
        await (record / "status.json").write_text(
            json.dumps(
                {
                    "$schema": "specle://schemas/change-status/1.0",
                    "project": "workspace",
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
        )
    await register_project(Path(control), "workspace", Path(workspace))
    result = await anyio.run_process(
        [sys.executable, "-m", "specle.main", "list", "--json"], cwd=workspace
    )
    row = json.loads(result.stdout)["changes"][0]
    assert str(control / "changes" / "example") in row["diagnostic"]
    assert str(control / "archive" / "example") in row["diagnostic"]


@pytest.mark.anyio
async def test_inventory_reads_bound_specs_and_local_selection(tmp_path: Path) -> None:
    workspace = anyio.Path(tmp_path / "project")
    local = workspace / ".specle"
    await local.mkdir(parents=True)
    await (local / "specle.dir").write_text("../control\n")
    await (local / "current-change").write_text("example\n")
    spec = anyio.Path(tmp_path / "control" / "changes" / "example")
    await spec.mkdir(parents=True)
    await (spec / "story.md").write_text("# Example\n")
    await (spec / "status.json").write_text(
        json.dumps(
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
    )

    snapshot = await ChangeRecord.snapshot(Path(workspace))

    assert [record.name for record in snapshot.active] == ["example"]
    assert snapshot.selected_name == "example"

    archived = anyio.Path(tmp_path / "control" / "archive" / "old-example")
    await archived.mkdir(parents=True)
    await (archived / "status.json").write_text(
        await (spec / "status.json").read_text()
    )
    snapshot = await ChangeRecord.snapshot(Path(workspace))
    assert [record.name for record in snapshot.archived] == ["old-example"]


@pytest.mark.anyio
async def test_context_lock_uses_bound_control_directory(tmp_path: Path) -> None:
    workspace = anyio.Path(tmp_path / "project")
    await (workspace / ".specle").mkdir(parents=True)
    control = anyio.Path(tmp_path / "control")
    await control.mkdir()
    await (workspace / ".specle" / "specle.dir").write_text(str(control))
    command = [sys.executable, "-m", "specle.main"]

    result = await anyio.run_process([*command, "lock", "--context"], cwd=workspace)
    try:
        assert await (control / "context.lock").exists()
    finally:
        await anyio.run_process(
            [*command, "unlock", result.stdout.decode().strip()], cwd=workspace
        )


@pytest.mark.anyio
async def test_bound_control_locks_are_gitignored(tmp_path: Path) -> None:
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    control = anyio.Path(tmp_path / "control")
    await control.mkdir()
    workspace = anyio.Path(tmp_path / "project")
    await (workspace / ".specle").mkdir(parents=True)
    await (workspace / ".specle" / "specle.dir").write_text(str(control))
    command = [sys.executable, "-m", "specle.main"]
    result = await anyio.run_process([*command, "lock", "--context"], cwd=workspace)
    try:
        ignored = await anyio.run_process(
            ["git", "-C", str(tmp_path), "check-ignore", "-q", "control/context.lock"],
            check=False,
        )
        assert ignored.returncode == 0
    finally:
        await anyio.run_process(
            [*command, "unlock", result.stdout.decode().strip()], cwd=workspace
        )


@pytest.mark.anyio
async def test_paths_command_reports_shared_and_local_locations(tmp_path: Path) -> None:
    local = anyio.Path(tmp_path / ".specle")
    await local.mkdir()
    await anyio.Path(tmp_path.parent / "shared").mkdir(exist_ok=True)
    await (local / "specle.dir").write_text("../shared\n")

    result = await anyio.run_process(
        [sys.executable, "-m", "specle.main", "paths"], cwd=tmp_path
    )
    paths = json.loads(result.stdout)

    assert paths["control"] == str(tmp_path.parent / "shared")
    assert paths["current_change"] == str(tmp_path / ".specle" / "current-change")


@pytest.mark.anyio
@pytest.mark.parametrize("lock_args", [["example"], ["--context"]])
async def test_shared_worktrees_contend_on_the_same_lock(
    tmp_path: Path, lock_args: list[str]
) -> None:
    control = anyio.Path(tmp_path / "control")
    await control.mkdir()
    workspaces = [anyio.Path(tmp_path / name) for name in ("first", "second")]
    for workspace in workspaces:
        await (workspace / ".specle").mkdir(parents=True)
        await (workspace / ".specle" / "specle.dir").write_text(str(control))
    command = [sys.executable, "-m", "specle.main"]
    held = await anyio.run_process([*command, "lock", *lock_args], cwd=workspaces[0])
    holder = held.stdout.decode().strip()
    holders = [holder]
    waiter = await anyio.open_process([*command, "lock", *lock_args], cwd=workspaces[1])
    try:
        await anyio.sleep(0.2)
        assert waiter.returncode is None
        await anyio.run_process([*command, "unlock", holder], cwd=workspaces[0])
        holders.clear()
        assert waiter.stdout is not None
        with anyio.fail_after(10):
            next_holder = (await waiter.stdout.receive()).decode().strip()
            assert await waiter.wait() == 0
        await anyio.run_process([*command, "unlock", next_holder], cwd=workspaces[1])
    finally:
        for remaining in holders:
            await anyio.run_process(
                [*command, "unlock", remaining], cwd=workspaces[0], check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()
