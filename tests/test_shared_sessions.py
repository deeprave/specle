from pathlib import Path

import anyio
import pytest
from filelock import AsyncFileLock

from specle.session_registry import (
    SessionRegistryError,
    list_sessions,
    register_session,
    remove_session,
)


@pytest.mark.anyio
async def test_registers_each_spec_in_its_own_record(tmp_path: Path) -> None:
    runtime = anyio.Path(tmp_path / ".specle")
    await runtime.mkdir()
    association = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(tmp_path / "tree"),
        "client": "codex",
        "state": "ready",
    }

    await register_session(tmp_path, association)

    records = await list_sessions(tmp_path)
    assert len(records) == 1
    assert records[0]["spec"] == "example"
    assert await (runtime / "sessions" / "example.json").is_file()


@pytest.mark.anyio
async def test_one_spec_cannot_be_registered_to_two_worktrees(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    association = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
        "client": "codex",
        "state": "ready",
    }
    await register_session(tmp_path, association)

    with pytest.raises(SessionRegistryError, match="change already registered"):
        await register_session(
            tmp_path, {**association, "worktree": str(tmp_path / "two")}
        )


@pytest.mark.anyio
async def test_one_worktree_cannot_be_registered_to_two_specs(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    association = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
        "client": "codex",
        "state": "ready",
    }
    await register_session(tmp_path, association)

    with pytest.raises(SessionRegistryError, match="worktree already registered"):
        await register_session(tmp_path, {**association, "spec": "another"})


@pytest.mark.anyio
async def test_reuses_worktree_for_another_change(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    original = {
        "spec": "first",
        "branch": "feature/first",
        "worktree": str(tmp_path / "tree"),
        "client": "codex",
        "state": "ready",
    }
    await register_session(tmp_path, original)
    previous = (await list_sessions(tmp_path))[0]

    await remove_session(tmp_path, previous["worktree"], previous["revision"])
    await register_session(
        tmp_path, {**original, "spec": "second", "branch": "feature/second"}
    )

    current = await list_sessions(tmp_path)
    assert len(current) == 1
    assert (current[0]["spec"], current[0]["branch"], current[0]["worktree"]) == (
        "second",
        "feature/second",
        original["worktree"],
    )


@pytest.mark.anyio
async def test_remove_session_by_worktree_and_revision(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    association = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
        "client": "codex",
        "state": "ready",
    }
    await register_session(tmp_path, association)
    record = (await list_sessions(tmp_path))[0]

    await remove_session(tmp_path, record["worktree"], record["revision"])

    assert await list_sessions(tmp_path) == []


@pytest.mark.anyio
async def test_external_registry_records_are_ignored_by_git(tmp_path: Path) -> None:
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    control = anyio.Path(tmp_path / "shared")
    await control.mkdir()
    workspace = anyio.Path(tmp_path / "project")
    await (workspace / ".specle").mkdir(parents=True)
    await (workspace / ".specle" / "specle.dir").write_text(str(control))
    association = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(workspace),
        "client": "codex",
        "state": "ready",
    }

    await register_session(Path(workspace), association)
    ignored = await anyio.run_process(
        [
            "git",
            "-C",
            str(tmp_path),
            "check-ignore",
            "-q",
            "shared/sessions/example.json",
        ],
        check=False,
    )
    assert ignored.returncode == 0


@pytest.mark.anyio
async def test_listing_waits_for_session_registry_lock(tmp_path: Path) -> None:
    runtime = anyio.Path(tmp_path / ".specle")
    await runtime.mkdir()
    await register_session(
        tmp_path,
        {
            "spec": "example",
            "branch": "feature/example",
            "worktree": str(tmp_path / "tree"),
            "client": "codex",
            "state": "ready",
        },
    )
    started = anyio.Event()
    finished = anyio.Event()

    async def read_sessions() -> None:
        started.set()
        assert len(await list_sessions(tmp_path)) == 1
        finished.set()

    lock = AsyncFileLock(str(runtime / "sessions" / ".lock"), run_in_executor=False)
    await lock.acquire()
    try:
        async with anyio.create_task_group() as group:
            group.start_soon(read_sessions)
            await started.wait()
            await anyio.sleep(0.2)
            assert not finished.is_set()
            await lock.release()
            with anyio.fail_after(5):
                await finished.wait()
    finally:
        if lock.is_locked:
            await lock.release()
