"""Shared session registry behaviour across worktrees and processes."""

import json
import sys
from pathlib import Path

import anyio
import pytest

import specle.session_registry as registry
from specle.main import main
from specle.session_registry import (
    SessionRegistryError,
    list_sessions,
    register_session,
    remove_session,
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX"):
        monkeypatch.delenv(name, raising=False)
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    await (anyio.Path(tmp_path) / ".specle/.gitignore").write_text(
        "/sessions.json\n/sessions.lock\n/.sessions.json.*.tmp\n"
    )
    return tmp_path


@pytest.mark.anyio
async def test_cleanup_preserves_refreshed_association(repository: Path) -> None:
    entry = {
        "spec": "one",
        "branch": "feature/one",
        "worktree": "/tmp/one",
        "client": "codex",
        "state": "ready",
    }
    await register_session(repository, entry)
    inspected = (await list_sessions(repository))[0]
    await register_session(repository, entry)
    replacement = (await list_sessions(repository))[0]
    with pytest.raises(SessionRegistryError, match="association changed"):
        await remove_session(repository, entry["worktree"], inspected["revision"])
    assert await list_sessions(repository) == [replacement]
    await remove_session(repository, entry["worktree"], replacement["revision"])
    assert await list_sessions(repository) == []


@pytest.mark.anyio
async def test_registry_reads_and_updates_known_associations(repository: Path) -> None:
    first = {
        "spec": "one",
        "branch": "feature/one",
        "worktree": "/tmp/one",
        "client": "codex",
        "state": "ready",
    }
    second = {
        "spec": "two",
        "branch": "feature/two",
        "worktree": "/tmp/two",
        "client": "claude",
        "state": "pending",
    }
    assert await list_sessions(repository) == []
    await register_session(repository, first)
    await register_session(repository, second)
    entries = await list_sessions(repository)
    assert [
        {k: v for k, v in entry.items() if k != "revision"} for entry in entries
    ] == [first, second]
    await remove_session(repository, "/tmp/one", entries[0]["revision"])
    assert await list_sessions(repository) == [entries[1]]


@pytest.mark.anyio
async def test_registry_does_not_replace_a_different_worktree_association(
    repository: Path,
) -> None:
    first = {
        "spec": "one",
        "branch": "feature/one",
        "worktree": "/tmp/one",
        "client": "codex",
        "state": "ready",
    }
    await register_session(repository, first)
    original = await list_sessions(repository)
    with pytest.raises(SessionRegistryError, match="already registered"):
        await register_session(
            repository, {**first, "spec": "two", "branch": "feature/two"}
        )
    assert await list_sessions(repository) == original


@pytest.mark.anyio
async def test_failed_registry_write_preserves_entries_and_releases_lock(
    repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = {
        "spec": "one",
        "branch": "feature/one",
        "worktree": "/tmp/one",
        "client": "codex",
        "state": "ready",
    }
    second = {
        "spec": "two",
        "branch": "feature/two",
        "worktree": "/tmp/two",
        "client": "codex",
        "state": "ready",
    }
    await register_session(repository, first)
    first_saved = await list_sessions(repository)
    original = registry.replace_text

    async def fail_write(*args: object, **kwargs: object) -> None:
        raise OSError("simulated write failure")

    monkeypatch.setattr(registry, "replace_text", fail_write)
    with pytest.raises(OSError, match="simulated"):
        await register_session(repository, second)
    assert await list_sessions(repository) == first_saved
    monkeypatch.setattr(registry, "replace_text", original)
    with anyio.fail_after(3):
        await register_session(repository, second)
    entries = await list_sessions(repository)
    assert entries[0] == first_saved[0]
    assert {k: v for k, v in entries[1].items() if k != "revision"} == second


@pytest.mark.anyio
async def test_registry_keeps_updates_from_independent_processes(
    repository: Path,
) -> None:
    script = (
        "import anyio,sys; from pathlib import Path; "
        "from specle.session_registry import register_session; "
        "entry={'spec':sys.argv[2], 'branch':'feature/'+sys.argv[2], "
        "'worktree':'/tmp/'+sys.argv[2], 'client':'test', 'state':'ready'}; "
        "anyio.run(register_session, Path(sys.argv[1]), entry)"
    )

    async def register(name: str) -> None:
        await anyio.run_process([sys.executable, "-c", script, str(repository), name])

    async with anyio.create_task_group() as group:
        for number in range(8):
            group.start_soon(register, f"spec-{number}")
    sessions = await list_sessions(repository)
    assert {entry["spec"] for entry in sessions} == {f"spec-{n}" for n in range(8)}
    data = json.loads(
        await (anyio.Path(repository) / ".specle/sessions.json").read_text()
    )
    assert len(data["sessions"]) == 8


@pytest.mark.anyio
async def test_registry_is_shared_between_git_worktrees(repository: Path) -> None:
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repository),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "--allow-empty",
            "-qm",
            "initial",
        ]
    )
    worktree = repository.parent / f"{repository.name}-linked"
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repository),
            "worktree",
            "add",
            "--detach",
            str(worktree),
            "HEAD",
        ]
    )
    entry = {
        "spec": "example",
        "branch": "feature/example",
        "worktree": str(worktree),
        "client": "codex",
        "state": "ready",
    }
    await register_session(worktree, entry)
    saved = (await list_sessions(repository))[0]
    assert {k: v for k, v in saved.items() if k != "revision"} == entry


@pytest.mark.anyio
async def test_registry_cli_registers_and_lists(
    repository: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(repository)
    await main(
        [
            "session-registry",
            "register",
            "--spec",
            "example",
            "--branch",
            "feature/example",
            "--worktree",
            "/tmp/example",
            "--client",
            "codex",
            "--state",
            "ready",
        ]
    )
    await main(["session-registry", "list"])
    saved = json.loads(capsys.readouterr().out)["sessions"][0]
    assert saved["spec"] == "example"
    await main(
        [
            "session-registry",
            "remove",
            "--worktree",
            "/tmp/example",
            "--revision",
            saved["revision"],
        ]
    )
    assert await list_sessions(repository) == []
