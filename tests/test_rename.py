"""Rename changes and preserve the appropriate live references."""

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import anyio
import pytest

from specle.main import main


async def write_json(path: anyio.Path, value: object) -> None:
    await path.parent.mkdir(parents=True, exist_ok=True)
    await path.write_text(json.dumps(value, indent=2) + "\n")


@pytest.mark.anyio
async def test_rename_preflight_is_unlocked_and_updates_follow_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import rename

    source = anyio.Path(tmp_path / ".specle" / "changes" / "old")
    await write_json(source / "status.json", {"kind": "feature", "status": "defined"})
    await (source / "story.md").write_text(".specle/changes/old\n")
    capability = anyio.Path(tmp_path / ".specle" / "capability" / "test.md")
    await capability.parent.mkdir(parents=True)
    await capability.write_text("## Pending changes\n### old\n")
    await write_json(
        anyio.Path(tmp_path / ".specle" / "context.json"),
        {"todos": [{"change": "old"}]},
    )
    session = anyio.Path(tmp_path / ".specle" / "sessions" / "old.json")
    await write_json(session, {"spec": "old", "worktree": str(tmp_path)})
    active = 0
    original_lock, original_file_lock, original_preflight, original_write = (
        rename.collection_lock,
        rename.AsyncFileLock,
        rename._preflight_rename,
        rename.replace_text,
    )

    @asynccontextmanager
    async def tracked_lock(path: Path, *, exclusive: bool):
        nonlocal active
        assert active == 0
        async with original_lock(path, exclusive=exclusive):
            active += 1
            try:
                yield
            finally:
                active -= 1

    @asynccontextmanager
    async def tracked_file_lock(*args: Any, **kwargs: Any):
        nonlocal active
        assert active == 0
        async with original_file_lock(*args, **kwargs):
            active += 1
            try:
                yield
            finally:
                active -= 1

    async def preflight(*args: Any, **kwargs: Any) -> bool:
        assert active == 0
        return await original_preflight(*args, **kwargs)

    async def write(path: anyio.Path, text: str, **kwargs: Any) -> None:
        assert await (source.parent / "new").is_dir()
        await original_write(path, text, **kwargs)

    monkeypatch.setattr(rename, "collection_lock", tracked_lock)
    monkeypatch.setattr(rename, "AsyncFileLock", tracked_file_lock)
    monkeypatch.setattr(rename, "_preflight_rename", preflight)
    monkeypatch.setattr(rename, "replace_text", write)
    await rename.rename_change(tmp_path, "old", "new")
    assert (
        await (source.parent / "new" / "story.md").read_text()
        == ".specle/changes/new\n"
    )
    assert "### new" in await capability.read_text()
    assert json.loads(await (session.parent / "new.json").read_text())["spec"] == "new"


@pytest.mark.anyio
async def test_reconciliation_rename_preflight_is_unlocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import reconcile, rename

    source = anyio.Path(tmp_path / ".specle" / "changes" / "old")
    archive = anyio.Path(tmp_path / ".specle" / "archive" / "old")
    for directory in (source, archive):
        await write_json(
            directory / "status.json", {"kind": "feature", "status": "defined"}
        )
    active = 0
    original_lock, original_preflight = (
        reconcile.collection_lock,
        rename._preflight_rename,
    )

    @asynccontextmanager
    async def tracked_lock(path: Path, *, exclusive: bool):
        nonlocal active
        assert active == 0
        async with original_lock(path, exclusive=exclusive):
            active += 1
            try:
                yield
            finally:
                active -= 1

    async def preflight(*args: Any, **kwargs: Any) -> bool:
        assert active == 0
        return await original_preflight(*args, **kwargs)

    monkeypatch.setattr(reconcile, "collection_lock", tracked_lock)
    monkeypatch.setattr(rename, "collection_lock", tracked_lock)
    monkeypatch.setattr(rename, "_preflight_rename", preflight)
    await reconcile.rename_active(tmp_path, "old", "new")
    assert await (source.parent / "new" / "status.json").is_file()
    assert await (archive / "status.json").is_file()


@pytest.mark.anyio
async def test_rename_reports_incomplete_followup_without_undoing_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import rename

    source = anyio.Path(tmp_path / ".specle" / "changes" / "old")
    await write_json(source / "status.json", {"kind": "feature", "status": "defined"})
    await (source / "story.md").write_text(".specle/changes/old\n")

    async def fail_write(path: anyio.Path, text: str, **kwargs: Any) -> None:
        raise OSError("write failed")

    monkeypatch.setattr(rename, "replace_text", fail_write)
    with pytest.raises(rename.ReconcileError, match="renamed old to new.*incomplete"):
        await rename.rename_change(tmp_path, "old", "new")
    assert not await source.exists()
    assert await (source.parent / "new" / "status.json").is_file()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
@pytest.mark.parametrize("reconcile", [False, True])
async def test_rename_rejects_linked_collection_lock(
    tmp_path: Path, reconcile: bool
) -> None:
    from specle import reconcile as reconcile_module
    from specle import rename

    source = anyio.Path(tmp_path / ".specle" / "changes" / "old")
    archive = anyio.Path(tmp_path / ".specle" / "archive" / "old")
    for directory in (source, archive) if reconcile else (source,):
        await write_json(
            directory / "status.json", {"kind": "feature", "status": "defined"}
        )
    await (source.parent / ".lock").symlink_to(tmp_path / "outside")
    with pytest.raises(rename.ReconcileError, match="linked rename lock"):
        if reconcile:
            await reconcile_module.rename_active(tmp_path, "old", "new")
        else:
            await rename.rename_change(tmp_path, "old", "new")
    assert await source.is_dir()


@pytest.mark.anyio
@pytest.mark.parametrize("stash_ref", [None, "refs/specle/pause/saved"])
async def test_rename_rejects_paused_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stash_ref: str | None
) -> None:
    change = anyio.Path(tmp_path) / ".specle" / "changes" / "old"
    await write_json(change / "status.json", {"kind": "feature", "status": "defined"})
    await write_json(change / ".paused.json", {"spec": "old", "stash_ref": stash_ref})
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit, match="paused"):
        await main(["rename", "old", "new"])

    assert await (change / "status.json").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("selector", ["current-change", "current-sidecars"])
async def test_shared_rename_refuses_selected_target_without_changing_selector(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, selector: str
) -> None:
    project = anyio.Path(tmp_path / "project")
    local = project / ".specle"
    shared = anyio.Path(tmp_path / "shared")
    await write_json(
        shared / "changes" / "old" / "status.json",
        {"kind": "feature", "status": "defined"},
    )
    await local.mkdir(parents=True)
    await (local / "specle.dir").write_text(str(shared))
    await (local / selector).write_text("old\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="selected"):
        await main(["rename", "old", "new"])

    assert await (local / selector).read_text() == "old\n"
    assert await (shared / "changes" / "old" / "status.json").exists()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
@pytest.mark.parametrize("selector", ["current-change", "current-sidecars"])
@pytest.mark.parametrize("reconcile", [False, True])
@pytest.mark.parametrize("foreign", [False, True])
async def test_shared_rename_refuses_dangling_selector(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    selector: str,
    reconcile: bool,
    foreign: bool,
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await anyio.run_process(["git", "init", "-q", str(project)])
    local = anyio.Path(project / ".specle")
    await local.mkdir()
    await (local / "specle.dir").write_text(str(shared))
    affected = local
    if foreign:
        other = tmp_path / "beta"
        await anyio.run_process(["git", "init", "-q", str(other)])
        affected = anyio.Path(other / ".specle")
        await affected.mkdir()
        await (affected / "specle.dir").write_text(str(shared))
    broken = affected / selector
    await broken.symlink_to(affected / "missing-selector")
    record = {"kind": "feature", "status": "defined", "project": "alpha"}
    await write_json(anyio.Path(shared / "changes" / "old" / "status.json"), record)
    if reconcile:
        await write_json(anyio.Path(shared / "archive" / "old" / "status.json"), record)
    await register_project(shared, "alpha", project)
    if foreign:
        await register_project(shared, "beta", tmp_path / "beta")
    monkeypatch.chdir(project)
    args = (
        ["reconcile", "diagnose", "old", "--rename-active", "new"]
        if reconcile
        else ["rename", "old", "new"]
    )
    with pytest.raises(SystemExit, match="cannot inspect.*selector"):
        await main(args)
    assert await broken.is_symlink()
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
async def test_shared_rename_refuses_uninspectable_selector_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, other, shared = tmp_path / "alpha", tmp_path / "beta", tmp_path / "shared"
    for checkout in (project, other):
        await anyio.run_process(["git", "init", "-q", str(checkout)])
    local = anyio.Path(project / ".specle")
    await local.mkdir()
    await (local / "specle.dir").write_text(str(shared))
    await anyio.Path(other / ".specle").symlink_to(
        other / "missing", target_is_directory=True
    )
    await write_json(
        anyio.Path(shared / "changes" / "old" / "status.json"),
        {"kind": "feature", "status": "defined", "project": "alpha"},
    )
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", other)
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="cannot inspect.*selector"):
        await main(["rename", "old", "new"])
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
async def test_shared_preflight_rejects_non_file_selector_cross_platform(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from subprocess import CompletedProcess

    from specle.paths import SpeclePaths
    from specle.project_registry import register_project
    from specle.rename import ReconcileError, _preflight_rename

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle" / "current-change").mkdir(parents=True)
    record = anyio.Path(shared / "changes" / "old")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await register_project(shared, "alpha", project)

    async def fake_git(*args: object, **kwargs: object) -> CompletedProcess[bytes]:
        return CompletedProcess(
            args=[], returncode=0, stdout=f"worktree {project}\0".encode(), stderr=b""
        )

    monkeypatch.setattr("specle.rename.anyio.run_process", fake_git)
    with pytest.raises(ReconcileError, match="cannot inspect selector"):
        await _preflight_rename(
            project,
            SpeclePaths(project, shared),
            record,
            {project},
            anyio.Path(shared / "sessions"),
        )


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows junction behaviour")
async def test_shared_preflight_rejects_dangling_selector_junction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from subprocess import CompletedProcess

    from specle.paths import SpeclePaths
    from specle.project_registry import register_project
    from specle.rename import ReconcileError, _preflight_rename

    project, other, shared, target = (
        tmp_path / name for name in ("alpha", "beta", "shared", "junction-target")
    )
    for path in (project, other, target):
        await anyio.Path(path).mkdir()
    junction = other / ".specle"
    await anyio.run_process(["cmd", "/c", "mklink", "/J", str(junction), str(target)])
    await anyio.Path(target).rmdir()
    record = anyio.Path(shared / "changes" / "old")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", other)

    async def fake_git(args: list[str], **kwargs: object) -> CompletedProcess[bytes]:
        return CompletedProcess(
            args=[], returncode=0, stdout=f"worktree {args[2]}\0".encode(), stderr=b""
        )

    monkeypatch.setattr("specle.rename.anyio.run_process", fake_git)
    with pytest.raises(ReconcileError, match="cannot inspect selector directory"):
        await _preflight_rename(
            project,
            SpeclePaths(project, shared),
            record,
            {project},
            anyio.Path(shared / "sessions"),
        )


@pytest.mark.anyio
async def test_rename_does_not_rewrite_unrelated_code_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "docs" / "status.json",
        {"kind": "feature", "status": "defined"},
    )
    other = root / "changes" / "other"
    await write_json(other / "status.json", {"kind": "feature", "status": "defined"})
    await (other / "story.md").write_text("See `docs/LAYOUT.md`.\n")
    monkeypatch.chdir(tmp_path)

    await main(["rename", "docs", "documentation"])

    assert await (other / "story.md").read_text() == "See `docs/LAYOUT.md`.\n"


@pytest.mark.anyio
async def test_rename_does_not_block_on_unrelated_paused_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old" / "status.json",
        {"kind": "feature", "status": "defined"},
    )
    other = root / "changes" / "paused" / ".paused.json"
    marker = {"spec": "paused", "stash_ref": "refs/specle/pause/saved"}
    await write_json(other, marker)
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old", "new"])

    assert json.loads(await other.read_text()) == marker
    assert await (root / "changes" / "new" / "status.json").exists()


@pytest.mark.anyio
async def test_shared_rename_refuses_selection_in_registered_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = anyio.Path(tmp_path / "project")
    other = anyio.Path(tmp_path / "other")
    shared = anyio.Path(tmp_path / "shared")
    await write_json(
        shared / "changes" / "old" / "status.json",
        {"kind": "feature", "status": "defined"},
    )
    await write_json(
        shared / "sessions" / "old.json",
        {"spec": "old", "worktree": str(other), "branch": "main"},
    )
    for worktree in (project, other):
        await (worktree / ".specle").mkdir(parents=True)
        await (worktree / ".specle" / "specle.dir").write_text(str(shared))
    await (other / ".specle" / "current-change").write_text("old\n")
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="selected"):
        await main(["rename", "old", "new"])

    assert await (other / ".specle" / "current-change").read_text() == "old\n"
    assert await (shared / "changes" / "old" / "status.json").exists()


@pytest.mark.anyio
async def test_shared_rename_checks_other_registered_project_without_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    project, other, tree, shared = (
        tmp_path / name for name in ("alpha", "beta", "other-tree", "shared")
    )
    for repo in (project, other):
        await anyio.run_process(["git", "init", "-q", str(repo)])
        await anyio.run_process(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "--allow-empty",
                "-qm",
                "initial",
            ]
        )
    await anyio.run_process(
        ["git", "-C", str(other), "worktree", "add", "-qb", "other", str(tree)]
    )
    for checkout in (project, other, tree):
        await (anyio.Path(checkout) / ".specle").mkdir()
        await (anyio.Path(checkout) / ".specle" / "specle.dir").write_text(str(shared))
    await write_json(
        anyio.Path(shared / "changes" / "old" / "status.json"),
        {"kind": "feature", "status": "defined", "project": "alpha"},
    )
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", other)
    selector = anyio.Path(tree / ".specle" / "current-sidecars")
    await selector.write_text("old\n")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="selected"):
        await main(["rename", "old", "new"])
    assert await selector.read_text() == "old\n"
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
async def test_shared_rename_refuses_unavailable_registered_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    await anyio.run_process(["git", "init", "-q", str(project)])
    await write_json(
        anyio.Path(shared / "changes" / "old" / "status.json"),
        {"kind": "feature", "status": "defined", "project": "alpha"},
    )
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", tmp_path / "unavailable")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="checkout unavailable"):
        await main(["rename", "old", "new"])
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
async def test_shared_rename_refuses_foreign_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await anyio.run_process(["git", "init", "-q", str(project)])
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    await write_json(
        anyio.Path(shared / "changes" / "old" / "status.json"),
        {"kind": "feature", "status": "defined", "project": "beta"},
    )
    await register_project(shared, "alpha", project)
    other = tmp_path / "beta"
    await anyio.run_process(["git", "init", "-q", str(other)])
    await register_project(shared, "beta", other)
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="belongs to project beta"):
        await main(["rename", "old", "new"])
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
async def test_shared_rename_does_not_modify_another_projects_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, other, shared = (tmp_path / name for name in ("alpha", "beta", "shared"))
    for repo in (project, other):
        await anyio.run_process(["git", "init", "-q", str(repo)])
        await (anyio.Path(repo) / ".specle").mkdir()
        await (anyio.Path(repo) / ".specle" / "specle.dir").write_text(str(shared))
    await write_json(
        anyio.Path(shared / "changes" / "old" / "status.json"),
        {
            "kind": "feature",
            "status": "defined",
            "project": "alpha",
            "dependencies": [],
            "relationships": [],
        },
    )
    foreign = anyio.Path(shared / "changes" / "foreign" / "status.json")
    await write_json(
        foreign,
        {
            "kind": "feature",
            "status": "defined",
            "project": "beta",
            "dependencies": ["old"],
            "relationships": [],
        },
    )
    before = await foreign.read_text()
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", other)
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="another project"):
        await main(["rename", "old", "new"])
    assert await foreign.read_text() == before
    assert await anyio.Path(shared / "changes" / "old").is_dir()


@pytest.mark.anyio
async def test_shared_reconcile_rename_checks_registered_project_worktrees(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, other, shared = (tmp_path / name for name in ("alpha", "beta", "shared"))
    for repo in (project, other):
        await anyio.run_process(["git", "init", "-q", str(repo)])
        await (anyio.Path(repo) / ".specle").mkdir()
        await (anyio.Path(repo) / ".specle" / "specle.dir").write_text(str(shared))
    for collection in ("changes", "archive"):
        await write_json(
            anyio.Path(shared / collection / "old" / "status.json"),
            {"kind": "feature", "status": "defined", "project": "alpha"},
        )
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", other)
    selector = anyio.Path(other / ".specle" / "current-change")
    await selector.write_text("old\n")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="selected"):
        await main(["reconcile", "diagnose", "old", "--rename-active", "new"])
    assert await selector.read_text() == "old\n"


@pytest.mark.anyio
async def test_shared_pause_recovery_refuses_foreign_pending_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await anyio.run_process(["git", "init", "-q", str(project)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(project),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-qm",
            "initial",
        ]
    )
    await (anyio.Path(project) / "work.txt").write_text("saved work")
    await anyio.run_process(
        ["git", "-C", str(project), "stash", "push", "-uqm", "saved"]
    )
    ref = "refs/specle/pause/example"
    await anyio.run_process(
        ["git", "-C", str(project), "update-ref", ref, "refs/stash"]
    )
    local = anyio.Path(project / ".specle")
    await local.mkdir()
    await (local / "specle.dir").write_text(str(shared))
    own, foreign = (
        anyio.Path(shared / "changes" / "example"),
        anyio.Path(shared / "changes" / "foreign"),
    )
    await anyio.Path(shared / "archive").mkdir(parents=True)
    await anyio.Path(shared / "capability").mkdir()
    await write_json(own / "status.json", {"project": "alpha"})
    marker = {
        "spec": "example",
        "stash_ref": ref,
        "worktree": str(project),
        "pending_renames": [{"old": "old-foreign", "new": "foreign"}],
    }
    await write_json(own / ".paused.json", marker)
    await write_json(foreign / "status.json", {"project": "beta"})
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", tmp_path / "beta")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="another project"):
        await main(["recover-renames", "--apply", "example"])
    assert json.loads(await (own / ".paused.json").read_text()) == marker
    assert not await (anyio.Path(project) / "work.txt").exists()


@pytest.mark.anyio
async def test_shared_pause_recovery_preserves_foreign_live_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await anyio.run_process(["git", "init", "-q", str(project)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(project),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-qm",
            "initial",
        ]
    )
    await (anyio.Path(project) / "work.txt").write_text("saved work")
    await anyio.run_process(
        ["git", "-C", str(project), "stash", "push", "-uqm", "saved"]
    )
    ref = "refs/specle/pause/example"
    await anyio.run_process(
        ["git", "-C", str(project), "update-ref", ref, "refs/stash"]
    )
    local = anyio.Path(project / ".specle")
    await local.mkdir()
    await (local / "specle.dir").write_text(str(shared))
    await anyio.Path(shared / "archive").mkdir(parents=True)
    await anyio.Path(shared / "capability").mkdir()
    own, foreign = (
        anyio.Path(shared / "changes" / "example"),
        anyio.Path(shared / "changes" / "foreign"),
    )
    await write_json(
        own / "status.json",
        {"project": "alpha", "dependencies": [], "relationships": []},
    )
    await write_json(
        own / ".paused.json",
        {
            "spec": "example",
            "stash_ref": ref,
            "worktree": str(project),
            "pending_renames": [{"old": "old-example", "new": "example"}],
        },
    )
    await write_json(
        foreign / "status.json",
        {"project": "beta", "dependencies": ["old-example"], "relationships": []},
    )
    before = await (foreign / "status.json").read_text()
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", tmp_path / "beta")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="another project"):
        await main(["recover-renames", "--apply", "example"])
    assert await (foreign / "status.json").read_text() == before
    assert (
        json.loads(await (own / ".paused.json").read_text())["rename_recovery"]
        == "applied"
    )


@pytest.mark.anyio
@pytest.mark.skipif(
    sys.platform == "win32", reason="unprivileged symlink availability varies"
)
async def test_shared_rename_does_not_traverse_linked_change_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    external = anyio.Path(tmp_path / "external")
    await write_json(
        shared / "changes" / "old" / "status.json",
        {"kind": "feature", "status": "defined"},
    )
    await external.mkdir()
    await (external / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined"})
    )
    await (external / "story.md").write_text("See `.specle/changes/old/story.md`.\n")
    await (shared / "changes" / "linked").symlink_to(external, target_is_directory=True)
    await (project / ".specle").mkdir(parents=True)
    await (project / ".specle" / "specle.dir").write_text(str(shared))
    await anyio.run_process(["git", "init", "-q", str(project)])
    await register_project(Path(shared), "project", Path(project))
    await write_json(
        shared / "changes" / "old" / "status.json",
        {"kind": "feature", "status": "defined", "project": "project"},
    )
    monkeypatch.chdir(Path(project))

    with pytest.raises(SystemExit, match="linked change"):
        await main(["rename", "old", "new"])

    assert (
        await (external / "story.md").read_text()
        == "See `.specle/changes/old/story.md`.\n"
    )
    assert await (shared / "changes" / "old" / "status.json").exists()


@pytest.mark.anyio
async def test_rename_updates_selected_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old-sidecar" / "status.json",
        {"kind": "bugfix", "status": "building"},
    )
    await (root / "current-sidecars").write_text("old-sidecar\nanother-sidecar\n")
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-sidecar", "new-sidecar"])

    assert (await (root / "current-sidecars").read_text()).splitlines() == [
        "new-sidecar",
        "another-sidecar",
    ]


@pytest.mark.anyio
async def test_rename_active_updates_live_references_and_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    old = root / "changes" / "old-change"
    await write_json(
        old / "status.json",
        {
            "kind": "feature",
            "status": "building",
            "dependencies": [],
            "relationships": [
                {
                    "change": "dependent",
                    "type": "bugfix",
                    "delivery": "with-related-change",
                }
            ],
        },
    )
    await write_json(
        root / "changes" / "dependent" / "status.json",
        {
            "kind": "bugfix",
            "status": "building",
            "dependencies": ["old-change"],
            "relationships": [
                {
                    "change": "old-change",
                    "type": "origin",
                    "delivery": "with-related-change",
                }
            ],
        },
    )
    await (old / "story.md").write_text("Preserved work\n")
    await (root / "current-change").write_text("old-change\n")
    await (root / "current-sidecars").write_text("dependent\n")
    await write_json(
        root / "sessions" / "old-change.json",
        {
            "spec": "old-change",
            "worktree": str(tmp_path),
            "branch": "main",
            "session_id": "stable",
            "revision": "previous",
        },
    )
    await write_json(
        old / ".reservation.json",
        {
            "spec": "old-change",
            "owner": {"id": "stable"},
            "participants": [],
            "created_at": 1,
        },
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-change", "new-change"])

    moved = root / "changes" / "new-change"
    assert await (moved / "story.md").read_text() == "Preserved work\n"
    dependent = json.loads(
        await (root / "changes" / "dependent" / "status.json").read_text()
    )
    assert dependent["dependencies"] == ["new-change"]
    assert dependent["relationships"][0]["change"] == "new-change"
    assert (await (root / "current-change").read_text()).strip() == "new-change"
    assert (await (root / "current-sidecars").read_text()).strip() == "dependent"
    session = json.loads(await (root / "sessions" / "new-change.json").read_text())
    assert (session["spec"], session["session_id"]) == ("new-change", "stable")
    assert session["revision"] != "previous"
    assert not await (root / "sessions" / "old-change.json").exists()
    assert not await old.exists()
    assert (
        json.loads(await (moved / ".reservation.json").read_text())["spec"]
        == "new-change"
    )


@pytest.mark.anyio
async def test_rename_archive_preserves_active_references_and_archive_contents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    old_archive = root / "archive" / "old-change"
    await write_json(
        old_archive / "status.json",
        {
            "kind": "feature",
            "status": "complete",
            "dependencies": ["old-change"],
            "relationships": [],
        },
    )
    await (old_archive / "story.md").write_text("Historic work\n")
    archive_status = await (old_archive / "status.json").read_bytes()
    active = root / "changes" / "old-change" / "status.json"
    await write_json(
        active,
        {
            "kind": "feature",
            "status": "building",
            "dependencies": ["old-change"],
            "relationships": [],
        },
    )
    active_status = await active.read_bytes()
    await (root / "current-change").write_text("old-change\n")
    monkeypatch.chdir(tmp_path)

    await main(["rename", "--archive", "old-change", "historic-change"])

    assert (
        await (root / "archive" / "historic-change" / "status.json").read_bytes()
        == archive_status
    )
    assert (
        await (root / "archive" / "historic-change" / "story.md").read_text()
        == "Historic work\n"
    )
    assert await active.read_bytes() == active_status
    assert (await (root / "current-change").read_text()).strip() == "old-change"


@pytest.mark.anyio
async def test_rename_requires_disambiguation_before_changing_either_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for collection in ("changes", "archive"):
        await write_json(
            root / collection / "old-change" / "status.json",
            {"kind": "feature", "status": "defined"},
        )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as error:
        await main(["rename", "old-change", "new-change"])

    diagnostic = str(error.value) + capsys.readouterr().err
    assert "--active" in diagnostic
    assert "--archive" in diagnostic
    assert await (root / "changes" / "old-change" / "status.json").exists()
    assert await (root / "archive" / "old-change" / "status.json").exists()
    assert not await (root / "changes" / "new-change").exists()
    assert not await (root / "archive" / "new-change").exists()


@pytest.mark.anyio
async def test_rename_clean_paused_change_preserves_pause_markers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    old = root / "changes" / "old-change"
    await write_json(old / "status.json", {"kind": "feature", "status": "building"})
    await write_json(
        old / ".paused.json",
        {"spec": "old-change", "stash_ref": None, "sidecars": ["sidecar"]},
    )
    await write_json(
        root / "changes" / "sidecar" / "status.json",
        {"kind": "bugfix", "status": "building"},
    )
    await write_json(
        root / "changes" / "sidecar" / ".paused.json",
        {"spec": "sidecar", "change": "old-change", "stash_ref": None},
    )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit, match="paused"):
        await main(["rename", "old-change", "new-change"])

    marker = json.loads(
        await (root / "changes" / "old-change" / ".paused.json").read_text()
    )
    sidecar = json.loads(
        await (root / "changes" / "sidecar" / ".paused.json").read_text()
    )
    assert marker["spec"] == "old-change"
    assert marker["sidecars"] == ["sidecar"]
    assert sidecar["change"] == "old-change"


@pytest.mark.anyio
async def test_rename_preserves_protected_pause_when_not_safely_rewritable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    old = root / "changes" / "old-change"
    await write_json(old / "status.json", {"kind": "feature", "status": "building"})
    marker = {"spec": "old-change", "stash_ref": "refs/specle/pause/unchanged"}
    await write_json(old / ".paused.json", marker)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit, match="paused"):
        await main(["rename", "old-change", "new-change"])

    assert json.loads(await (old / ".paused.json").read_text()) == marker


@pytest.mark.anyio
async def test_rename_preserves_malformed_pause_marker_for_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    old = root / "changes" / "old-change"
    await write_json(old / "status.json", {"kind": "feature", "status": "building"})
    marker = {"spec": "old-change", "stash_ref": None, "sidecars": "not-a-list"}
    await write_json(old / ".paused.json", marker)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit, match="pause"):
        await main(["rename", "old-change", "new-change"])

    assert json.loads(await (old / ".paused.json").read_text()) == marker


@pytest.mark.anyio
async def test_rename_updates_selection_in_registered_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old-change" / "status.json",
        {"kind": "feature", "status": "building"},
    )
    other = anyio.Path(tmp_path / "other")
    await (other / ".specle").mkdir(parents=True)
    await (other / ".specle" / "specle.dir").write_text(str(root))
    await (other / ".specle" / "current-change").write_text("old-change\n")
    await write_json(
        root / "sessions" / "old-change.json",
        {
            "spec": "old-change",
            "worktree": str(other),
            "branch": "feature",
            "session_id": "session",
            "revision": "before",
        },
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-change", "new-change"])

    assert (
        await (other / ".specle" / "current-change").read_text()
    ).strip() == "new-change"


@pytest.mark.anyio
async def test_rename_updates_context_change_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old-change" / "status.json",
        {"kind": "feature", "status": "building"},
    )
    await write_json(
        root / "context.json",
        {
            "todos": [{"subject": "Continue", "change": "old-change"}],
            "milestones": [{"subject": "Start", "change": "old-change"}],
        },
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-change", "new-change"])

    context = json.loads(await (root / "context.json").read_text())
    assert context["todos"][0]["change"] == "new-change"
    assert context["milestones"][0]["change"] == "new-change"


@pytest.mark.anyio
async def test_rename_preserves_existing_destination_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old-change" / "status.json",
        {"kind": "feature", "status": "building"},
    )
    destination = root / "changes" / "new-change"
    await destination.write_text("unrelated data")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit, match="exists"):
        await main(["rename", "old-change", "new-change"])

    assert await destination.read_text() == "unrelated data"
    assert await (root / "changes" / "old-change" / "status.json").exists()


@pytest.mark.anyio
async def test_rename_updates_pending_capability_ownership(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    await write_json(
        root / "changes" / "old-change" / "status.json",
        {"kind": "feature", "status": "building"},
    )
    capability = root / "capability" / "sample.md"
    await capability.parent.mkdir(parents=True)
    await capability.write_text(
        "# Capability\n\n## Pending changes\n\n### old-change\n\nWork in progress.\n"
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-change", "new-change"])

    assert "### new-change\n" in await capability.read_text()


@pytest.mark.anyio
async def test_rename_updates_identifiable_live_document_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    source = root / "changes" / "work"
    dependent = root / "changes" / "dependent"
    await write_json(source / "status.json", {"kind": "feature", "status": "building"})
    await write_json(
        dependent / "status.json", {"kind": "feature", "status": "defined"}
    )
    await (source / "capabilities.md").write_text("Source: `work/requirements.md`.\n")
    await (dependent / "design.md").write_text(
        "Depends on `work`; see [.specle/changes/work/story.md](../work/story.md). Ordinary work and .specle/changes/work-other/story.md continue.\n"
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "work", "renamed-work"])

    assert (
        await (root / "changes" / "renamed-work" / "capabilities.md").read_text()
        == "Source: `work/requirements.md`.\n"
    )
    text = await (dependent / "design.md").read_text()
    assert "`work`" in text
    assert ".specle/changes/renamed-work/story.md" in text
    assert "../renamed-work/story.md" in text
    assert "Ordinary work and .specle/changes/work-other/story.md continue." in text


@pytest.mark.anyio
async def test_rename_updates_unregistered_git_worktree_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    project = tmp_path / "project"
    project.mkdir()
    git = ["git", "--no-optional-locks", "-C", str(project)]
    try:
        await anyio.run_process([*git, "init", "-q"])
    except FileNotFoundError:
        pytest.skip("Git is unavailable")
    (project / "README").write_text("fixture\n")
    await anyio.run_process([*git, "add", "README"])
    await anyio.run_process(
        [
            *git,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "initial",
        ]
    )
    other = tmp_path / "other"
    await anyio.run_process([*git, "worktree", "add", "--detach", str(other)])
    root = anyio.Path(project / ".specle")
    await write_json(
        root / "changes" / "old-change" / "status.json",
        {"kind": "feature", "status": "building"},
    )
    selector = anyio.Path(other / ".specle" / "current-change")
    await selector.parent.mkdir(parents=True)
    await selector.write_text("old-change\n")
    monkeypatch.chdir(project)

    await main(["rename", "old-change", "new-change"])

    assert (await selector.read_text()).strip() == "new-change"
