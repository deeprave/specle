import json
from pathlib import Path

import anyio
import pytest
from filelock import AsyncFileLock

from specle.project_registry import list_projects, register_project
from specle.session_registry import (
    SessionRegistryError,
    list_sessions,
    register_session,
    remove_session,
)


@pytest.mark.anyio
async def test_session_remove_checks_git_worktree_and_closes_before_removing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from specle.main import main

    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    repo, worktree, other = tmp_path / "repo", tmp_path / "worktree", tmp_path / "other"
    await anyio.run_process(["git", "init", "-q", str(repo)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=t@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--allow-empty",
            "-qm",
            "initial",
        ]
    )
    await anyio.run_process(
        ["git", "-C", str(repo), "worktree", "add", "-qb", "work", str(worktree)]
    )
    await anyio.run_process(["git", "init", "-q", str(other)])
    await (anyio.Path(repo) / ".specle").mkdir()
    await register_session(
        repo, {"spec": "example", "branch": "work", "worktree": str(worktree)}
    )
    revision = (await list_sessions(repo))[0]["revision"]
    monkeypatch.chdir(repo)
    with pytest.raises(SystemExit, match="worktree"):
        await main(
            ["session", "remove", "--worktree", str(other), "--revision", revision]
        )
    assert len(await list_sessions(repo)) == 1
    await main(
        [
            "session",
            "remove",
            "--worktree",
            str(worktree),
            "--revision",
            revision,
            "--close-worktree",
        ]
    )
    assert not await anyio.Path(worktree).exists()
    assert await list_sessions(repo) == []


@pytest.mark.anyio
async def test_session_close_preserves_association_when_git_refuses(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from specle.session_registry import remove_session_checked

    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    repo, worktree = tmp_path / "repo", tmp_path / "worktree"
    await anyio.run_process(["git", "init", "-q", str(repo)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=t@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--allow-empty",
            "-qm",
            "initial",
        ]
    )
    await anyio.run_process(
        ["git", "-C", str(repo), "worktree", "add", "-qb", "work", str(worktree)]
    )
    await (anyio.Path(repo) / ".specle").mkdir()
    await register_session(
        repo, {"spec": "example", "branch": "work", "worktree": str(worktree)}
    )
    revision = (await list_sessions(repo))[0]["revision"]
    await (anyio.Path(worktree) / "unsaved.txt").write_text("keep")
    with pytest.raises(SessionRegistryError, match="worktree removal"):
        await remove_session_checked(repo, str(worktree), revision, close_worktree=True)
    assert await anyio.Path(worktree).is_dir()
    assert len(await list_sessions(repo)) == 1


@pytest.mark.anyio
async def test_local_session_does_not_register_project(
    tmp_path: Path,
) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    await register_session(
        tmp_path, {"spec": "example", "branch": "main", "worktree": str(tmp_path)}
    )
    entry = (await list_sessions(tmp_path))[0]
    await remove_session(tmp_path, str(tmp_path), entry["revision"])
    assert await list_projects(tmp_path / ".specle") == {}


@pytest.mark.anyio
async def test_session_registration_reports_partial_project_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import session_registry

    await (anyio.Path(tmp_path) / ".specle").mkdir()
    original = session_registry.replace_text

    async def fail_session(path: anyio.Path, contents: str, **kwargs: object) -> None:
        raise OSError("simulated write failure")

    monkeypatch.setattr(session_registry, "replace_text", fail_session)
    entry = {"spec": "example", "branch": "main", "worktree": str(tmp_path)}
    with pytest.raises(SessionRegistryError, match="incomplete"):
        await register_session(tmp_path, entry)
    assert await list_projects(tmp_path / ".specle") == {}
    assert await list_sessions(tmp_path) == []
    monkeypatch.setattr(session_registry, "replace_text", original)
    await register_session(tmp_path, entry)
    assert len(await list_sessions(tmp_path)) == 1


@pytest.mark.anyio
async def test_session_uses_registered_name_after_checkout_moves(
    tmp_path: Path,
) -> None:
    from specle.project_registry import register_project

    project = tmp_path / "renamed-checkout"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await register_project(project / ".specle", "original-name", project)
    await register_session(
        project, {"spec": "example", "branch": "main", "worktree": str(project)}
    )
    assert (await list_sessions(project))[0]["project"] == "original-name"


@pytest.mark.anyio
async def test_shared_session_rejects_project_mismatching_change(
    tmp_path: Path,
) -> None:
    project, shared = tmp_path / "beta", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "example")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await register_project(shared, "beta", project)
    with pytest.raises(SessionRegistryError, match="belongs to project alpha"):
        await register_session(
            project,
            {
                "spec": "example",
                "project": "beta",
                "branch": "main",
                "worktree": str(project),
            },
        )
    assert await list_sessions(project) == []


@pytest.mark.anyio
@pytest.mark.parametrize("explicit_project", [False, True])
async def test_shared_session_rejects_foreign_caller(
    tmp_path: Path, explicit_project: bool
) -> None:
    alpha, beta, shared = tmp_path / "alpha", tmp_path / "beta", tmp_path / "shared"
    for project in (alpha, beta):
        local = anyio.Path(project / ".specle")
        await local.mkdir(parents=True)
        await (local / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "beta-work")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "beta"}))
    await register_project(shared, "alpha", alpha)
    await register_project(shared, "beta", beta)
    entry = {"spec": "beta-work", "branch": "main", "worktree": str(beta)}
    if explicit_project:
        entry["project"] = "beta"
    with pytest.raises(SessionRegistryError, match="current project"):
        await register_session(alpha, entry)
    assert await list_sessions(alpha) == []


@pytest.mark.anyio
async def test_shared_session_rejects_previously_unknown_current_project(
    tmp_path: Path,
) -> None:
    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await anyio.Path(shared).mkdir()
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    with pytest.raises(SessionRegistryError, match="current project is not registered"):
        await register_session(
            project, {"spec": "alpha-work", "branch": "main", "worktree": str(project)}
        )
    assert await list_projects(shared) == {}
    assert await list_sessions(project) == []


@pytest.mark.anyio
async def test_shared_session_rejects_unregistered_same_name_caller(
    tmp_path: Path,
) -> None:
    genuine, impostor, shared = (
        tmp_path / "first" / "alpha",
        tmp_path / "second" / "alpha",
        tmp_path / "shared",
    )
    for project in (genuine, impostor):
        local = anyio.Path(project / ".specle")
        await local.mkdir(parents=True)
        await (local / "specle.dir").write_text(str(shared))
    await anyio.Path(shared).mkdir()
    await register_project(shared, "alpha", genuine)
    with pytest.raises(SessionRegistryError, match="current project"):
        await register_session(
            impostor,
            {
                "spec": "work",
                "project": "alpha",
                "branch": "main",
                "worktree": str(genuine),
            },
        )
    assert await list_sessions(impostor) == []


@pytest.mark.anyio
async def test_shared_session_rechecks_caller_under_project_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import session_registry
    from specle.project_registry import relocate_checkout

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "work")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await register_project(shared, "alpha", project)
    original = session_registry._write_session

    async def relocate_before_write(
        workspace: Path, entry: dict[str, str], *, shared: bool
    ) -> None:
        await relocate_checkout(
            tmp_path / "shared", "alpha", project, tmp_path / "moved"
        )
        await original(workspace, entry, shared=shared)

    monkeypatch.setattr(session_registry, "_write_session", relocate_before_write)
    with pytest.raises(SessionRegistryError, match="current project"):
        await register_session(
            project,
            {
                "spec": "work",
                "project": "alpha",
                "branch": "main",
                "worktree": str(project),
            },
        )
    assert await list_sessions(project) == []


@pytest.mark.anyio
async def test_shared_session_holds_project_lock_through_association_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import session_registry
    from specle.project_registry import relocate_checkout

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "work")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await register_project(shared, "alpha", project)
    writing, release, relocated = anyio.Event(), anyio.Event(), anyio.Event()
    original = session_registry.replace_text

    async def pause_write(
        path: anyio.Path, contents: str, *, mode: int | None = None
    ) -> None:
        writing.set()
        await release.wait()
        await original(path, contents, mode=mode)

    async def register() -> None:
        await register_session(
            project,
            {
                "spec": "work",
                "project": "alpha",
                "branch": "main",
                "worktree": str(project),
            },
        )

    async def relocate() -> None:
        await relocate_checkout(shared, "alpha", project, tmp_path / "moved")
        relocated.set()

    monkeypatch.setattr(session_registry, "replace_text", pause_write)
    async with anyio.create_task_group() as group:
        group.start_soon(register)
        await writing.wait()
        group.start_soon(relocate)
        await anyio.sleep(0.1)
        assert not relocated.is_set()
        release.set()
    assert relocated.is_set()


@pytest.mark.anyio
async def test_unregistered_same_name_checkouts_are_not_assumed_to_be_one_project(
    tmp_path: Path,
) -> None:
    caller, other, shared = (
        tmp_path / "first" / "alpha",
        tmp_path / "second" / "alpha",
        tmp_path / "shared",
    )
    for project in (caller, other):
        local = anyio.Path(project / ".specle")
        await local.mkdir(parents=True)
        await (local / "specle.dir").write_text(str(shared))
    await anyio.Path(shared).mkdir()
    with pytest.raises(SessionRegistryError, match="current project"):
        await register_session(
            caller,
            {
                "spec": "work",
                "project": "alpha",
                "branch": "main",
                "worktree": str(other),
            },
        )
    assert await list_sessions(caller) == []


@pytest.mark.anyio
async def test_shared_session_waits_for_change_lock(tmp_path: Path) -> None:
    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "example")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    done = anyio.Event()
    await register_project(shared, "alpha", project)

    async def register() -> None:
        await register_session(
            project,
            {
                "spec": "example",
                "project": "alpha",
                "branch": "main",
                "worktree": str(project),
            },
        )
        done.set()

    async with anyio.create_task_group() as group:
        async with AsyncFileLock(
            str(shared / "changes" / "example.lock"),
            run_in_executor=False,
            preserve_lock_file=True,
            fallback_to_soft=False,
        ):
            group.start_soon(register)
            await anyio.sleep(0.1)
            assert not done.is_set()
        await done.wait()
    assert len(await list_sessions(project)) == 1


@pytest.mark.anyio
async def test_shared_session_checks_saved_paused_ownership(tmp_path: Path) -> None:
    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    record = anyio.Path(shared / "changes" / "example")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    await (record / ".paused.json").write_text(
        json.dumps({"saved_status": {"project": "beta"}})
    )
    await register_project(shared, "alpha", project)
    with pytest.raises(SessionRegistryError, match="belongs to project beta"):
        await register_session(
            project,
            {
                "spec": "example",
                "project": "alpha",
                "branch": "main",
                "worktree": str(project),
            },
        )


@pytest.mark.anyio
async def test_project_is_inferred_for_project_owned_session(tmp_path: Path) -> None:
    runtime = anyio.Path(tmp_path / ".specle")
    await runtime.mkdir()
    await register_session(
        tmp_path, {"spec": "example", "branch": "main", "worktree": str(tmp_path)}
    )
    record = (await list_sessions(tmp_path))[0]
    assert record["project"] == tmp_path.name
    assert record["session_id"]


@pytest.mark.anyio
async def test_existing_session_remains_same_when_reopened(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    entry = {
        "spec": "example",
        "branch": "main",
        "worktree": str(tmp_path),
        "session_id": "original",
    }
    await register_session(tmp_path, entry)
    await register_session(
        tmp_path, {key: value for key, value in entry.items() if key != "session_id"}
    )
    assert (await list_sessions(tmp_path))[0]["session_id"] == "original"


@pytest.mark.anyio
async def test_existing_session_rejects_conflicting_identity(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    entry = {
        "spec": "example",
        "branch": "main",
        "worktree": str(tmp_path),
        "session_id": "original",
    }
    await register_session(tmp_path, entry)
    before = (await list_sessions(tmp_path))[0]
    with pytest.raises(SessionRegistryError, match="session identity"):
        await register_session(tmp_path, {**entry, "session_id": "different"})
    assert (await list_sessions(tmp_path))[0] == before


@pytest.mark.anyio
async def test_existing_project_owned_session_can_imply_project(tmp_path: Path) -> None:
    directory = anyio.Path(tmp_path / ".specle" / "sessions")
    await directory.mkdir(parents=True)
    await (directory / "example.json").write_text(
        json.dumps(
            {
                "spec": "example",
                "branch": "main",
                "worktree": str(tmp_path),
                "revision": "1",
            }
        )
    )
    assert (await list_sessions(tmp_path))[0]["project"] == tmp_path.name


@pytest.mark.anyio
@pytest.mark.parametrize("field", ["session_id", "host_id"])
@pytest.mark.parametrize("value", ["", "   "])
async def test_registration_rejects_blank_explicit_identity(
    tmp_path: Path, field: str, value: str
) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    entry = {
        "spec": "example",
        "branch": "main",
        "worktree": str(tmp_path),
        field: value,
    }
    with pytest.raises(SessionRegistryError, match="identity"):
        await register_session(tmp_path, entry)


@pytest.mark.anyio
async def test_registration_infers_project_from_registered_worktree(
    tmp_path: Path,
) -> None:
    caller = anyio.Path(tmp_path / "caller")
    worktree = anyio.Path(tmp_path / "target-project")
    await (caller / ".specle").mkdir(parents=True)
    await worktree.mkdir()
    await register_session(
        Path(caller), {"spec": "example", "branch": "main", "worktree": str(worktree)}
    )
    assert (await list_sessions(Path(caller)))[0]["project"] == "target-project"


@pytest.mark.anyio
async def test_shared_listing_does_not_guess_legacy_project(tmp_path: Path) -> None:
    project = anyio.Path(tmp_path / "project")
    shared = anyio.Path(tmp_path / "shared")
    await (project / ".specle").mkdir(parents=True)
    await (project / ".specle" / "specle.dir").write_text(str(shared))
    await (shared / "sessions").mkdir(parents=True)
    await (shared / "sessions" / "example.json").write_text(
        json.dumps({"spec": "example", "branch": "main", "worktree": str(project)})
    )
    assert "project" not in (await list_sessions(Path(project)))[0]


@pytest.mark.anyio
async def test_linked_worktree_uses_repository_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    repo = tmp_path / "project"
    tree = tmp_path / "different-worktree-name"
    await anyio.run_process(["git", "init", "-q", str(repo)])
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repo),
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
    await anyio.run_process(
        [
            "git",
            "-C",
            str(repo),
            "worktree",
            "add",
            "-q",
            "-b",
            "feature/test",
            str(tree),
        ]
    )
    await anyio.Path(repo / ".specle").mkdir()
    await register_session(
        tree, {"spec": "example", "branch": "feature/test", "worktree": str(tree)}
    )
    assert (await list_sessions(repo))[0]["project"] == "project"


@pytest.mark.anyio
async def test_sessions_keep_their_own_project_in_shared_registry(
    tmp_path: Path,
) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    for project in ("frontend", "backend"):
        await register_session(
            tmp_path,
            {
                "spec": f"{project}-work",
                "project": project,
                "branch": "main",
                "worktree": str(tmp_path / project),
            },
        )
    sessions = await list_sessions(tmp_path)
    assert {entry["spec"]: entry["project"] for entry in sessions} == {
        "frontend-work": "frontend",
        "backend-work": "backend",
    }


@pytest.mark.anyio
async def test_registers_each_spec_in_its_own_record(tmp_path: Path) -> None:
    runtime = anyio.Path(tmp_path / ".specle")
    await runtime.mkdir()
    association = {
        "spec": "example",
        "project": "example-project",
        "branch": "feature/example",
        "worktree": str(tmp_path / "tree"),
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
        "project": "example-project",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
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
        "project": "example-project",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
    }
    await register_session(tmp_path, association)

    with pytest.raises(SessionRegistryError, match="worktree already registered"):
        await register_session(tmp_path, {**association, "spec": "another"})


@pytest.mark.anyio
async def test_reuses_worktree_for_another_change(tmp_path: Path) -> None:
    await (anyio.Path(tmp_path) / ".specle").mkdir()
    original = {
        "spec": "first",
        "project": "example-project",
        "branch": "feature/first",
        "worktree": str(tmp_path / "tree"),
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
        "project": "example-project",
        "branch": "feature/example",
        "worktree": str(tmp_path / "one"),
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
        "project": tmp_path.name,
        "branch": "feature/example",
        "worktree": str(workspace),
    }

    await register_project(Path(control), tmp_path.name, Path(workspace))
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
            "project": "example-project",
            "branch": "feature/example",
            "worktree": str(tmp_path / "tree"),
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
