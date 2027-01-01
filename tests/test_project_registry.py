import json
from pathlib import Path

import anyio
import pytest

from specle.project_registry import (
    ProjectRegistryError,
    list_projects,
    register_project,
    require_change_owner,
    resolve_owner,
    resolve_project,
)


@pytest.mark.anyio
async def test_git_checkout_discovery_reports_git_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess

    from specle.paths import ControlDirectoryError, project_name
    from specle.project_registry import primary_checkout

    await (anyio.Path(tmp_path) / ".git").mkdir()

    async def failed_git(
        *args: object, **kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(
            [], 128, b"", b"fatal: repository unavailable"
        )

    monkeypatch.setattr(anyio, "run_process", failed_git)
    with pytest.raises(ControlDirectoryError, match="repository unavailable"):
        await project_name(tmp_path)
    with pytest.raises(ProjectRegistryError, match="repository unavailable"):
        await primary_checkout(tmp_path)


@pytest.mark.anyio
async def test_project_membership_is_independent_and_idempotent(tmp_path: Path) -> None:
    control = tmp_path / "control"
    checkout = tmp_path / "checkout"
    await anyio.Path(control).mkdir()
    await anyio.Path(checkout).mkdir()
    await register_project(control, "alpha", checkout)
    await register_project(control, "alpha", checkout)
    assert await list_projects(control) == {"alpha": [str(checkout)]}


@pytest.mark.anyio
async def test_checkout_cannot_be_claimed_by_another_project(tmp_path: Path) -> None:
    control = tmp_path / "control"
    checkout = tmp_path / "checkout"
    await anyio.Path(control).mkdir()
    await anyio.Path(checkout).mkdir()
    await register_project(control, "alpha", checkout)
    with pytest.raises(ProjectRegistryError, match="checkout"):
        await register_project(control, "beta", checkout)
    assert await list_projects(control) == {"alpha": [str(checkout)]}


@pytest.mark.anyio
async def test_concurrent_distinct_registrations_are_preserved(tmp_path: Path) -> None:
    control = tmp_path / "control"
    await anyio.Path(control).mkdir()
    for name in ("alpha", "beta"):
        await anyio.Path(tmp_path / name).mkdir()
    async with anyio.create_task_group() as group:
        for name in ("alpha", "beta"):
            group.start_soon(register_project, control, name, tmp_path / name)
    assert await list_projects(control) == {
        "alpha": [str(tmp_path / "alpha")],
        "beta": [str(tmp_path / "beta")],
    }


@pytest.mark.anyio
async def test_same_name_different_checkout_is_rejected(
    tmp_path: Path,
) -> None:
    control = tmp_path / "control"
    await anyio.Path(control).mkdir()
    first, second = tmp_path / "first", tmp_path / "second"
    await register_project(control, "alpha", first)
    with pytest.raises(ProjectRegistryError, match="different checkout"):
        await register_project(control, "alpha", second)
    assert await list_projects(control) == {"alpha": [str(first)]}


@pytest.mark.anyio
async def test_invalid_registry_is_not_overwritten(tmp_path: Path) -> None:
    control = anyio.Path(tmp_path)
    registry = control / ".projects.json"
    contents = json.dumps({"version": 1, "projects": {"alpha": ["relative"]}})
    await registry.write_text(contents)
    with pytest.raises(ProjectRegistryError, match="invalid"):
        await register_project(tmp_path, "beta", tmp_path / "beta")
    assert await registry.read_text() == contents


@pytest.mark.anyio
async def test_resolve_project_from_linked_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    control = tmp_path / "control"
    repo, tree = tmp_path / "repo", tmp_path / "other-tree"
    await anyio.Path(control).mkdir()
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
        ["git", "-C", str(repo), "worktree", "add", "-qb", "other", str(tree)]
    )
    await register_project(control, "alpha", repo)
    assert await resolve_project(control, tree) == "alpha"


@pytest.mark.anyio
async def test_resolution_reports_unknown_checkout(tmp_path: Path) -> None:
    await register_project(tmp_path, "alpha", tmp_path / "repo")
    with pytest.raises(ProjectRegistryError, match="project"):
        await resolve_project(tmp_path, tmp_path / "unrelated")


@pytest.mark.anyio
async def test_resolution_refuses_unavailable_registered_checkout(
    tmp_path: Path,
) -> None:
    missing = tmp_path / "missing"
    await register_project(tmp_path, "alpha", missing)
    with pytest.raises(ProjectRegistryError, match="unavailable"):
        await resolve_project(tmp_path, missing)


@pytest.mark.anyio
async def test_shared_connection_registers_only_after_preparation(
    tmp_path: Path,
) -> None:
    from specle.shared_control import connect_shared_control, prepare_shared_control

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await anyio.Path(project).mkdir()
    await prepare_shared_control(project, shared)
    assert await list_projects(shared) == {}
    await connect_shared_control(project, shared)
    assert await list_projects(shared) == {"alpha": [str(project)]}


@pytest.mark.anyio
async def test_conflicting_project_preflight_does_not_move_records(
    tmp_path: Path,
) -> None:
    from specle.shared_control import SharedControlError, prepare_shared_control

    project, shared, existing = (
        tmp_path / "alpha",
        tmp_path / "shared",
        tmp_path / "existing",
    )
    await anyio.Path(project / ".specle" / "changes" / "work").mkdir(parents=True)
    await anyio.Path(shared).mkdir()
    await register_project(shared, "alpha", existing)
    with pytest.raises(SharedControlError, match="project registration conflict"):
        await prepare_shared_control(project, shared)
    assert await anyio.Path(project / ".specle" / "changes" / "work").is_dir()


@pytest.mark.anyio
async def test_registration_conflict_does_not_hide_change_collisions(
    tmp_path: Path,
) -> None:
    from specle.shared_control import preflight_shared_records

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    for directory in (
        project / ".specle" / "changes" / "work",
        shared / "archive" / "work",
    ):
        await anyio.Path(directory).mkdir(parents=True)
        await anyio.Path(directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "defined", "project": "alpha"})
        )
    await register_project(shared, "alpha", tmp_path / "elsewhere")
    issues = await preflight_shared_records(project, shared)
    assert any("project registration conflict" in item for item in issues)
    assert any("conflicts with shared archive/work" in item for item in issues)


@pytest.mark.anyio
async def test_preflight_uses_registered_name_after_checkout_move(
    tmp_path: Path,
) -> None:
    from specle.shared_control import preflight_shared_records

    project, shared = tmp_path / "renamed", tmp_path / "shared"
    record = anyio.Path(project / ".specle" / "changes" / "work")
    await record.mkdir(parents=True)
    await (record / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined", "project": "original"})
    )
    await anyio.Path(shared).mkdir()
    await register_project(shared, "original", project)
    assert not any(
        "another project" in item
        for item in await preflight_shared_records(project, shared)
    )


@pytest.mark.anyio
async def test_connection_registration_can_retry_after_binding_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle import shared_control

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await anyio.Path(project).mkdir()
    await shared_control.prepare_shared_control(project, shared)
    original = shared_control.replace_text

    async def fail_binding(
        path: anyio.Path, contents: str, *, mode: int | None = None
    ) -> None:
        if path.name == "specle.dir":
            raise OSError("simulated failure")
        await original(path, contents, mode=mode)

    monkeypatch.setattr(shared_control, "replace_text", fail_binding)
    with pytest.raises(
        shared_control.SharedControlError, match="connection incomplete"
    ):
        await shared_control.connect_shared_control(project, shared)
    monkeypatch.setattr(shared_control, "replace_text", original)
    await shared_control.connect_shared_control(project, shared)
    assert await list_projects(shared) == {"alpha": [str(project)]}
    assert (
        await anyio.Path(project / ".specle" / "specle.dir").read_text()
    ).strip() == str(shared)


@pytest.mark.anyio
async def test_shared_record_owner_must_be_registered(tmp_path: Path) -> None:
    await register_project(tmp_path, "alpha", tmp_path / "alpha")
    assert (
        await resolve_owner(tmp_path, {"project": "alpha"}, local_project=None)
        == "alpha"
    )
    records: list[dict[str, object]] = [{}, {"project": ""}, {"project": "beta"}]
    for record in records:
        with pytest.raises(ProjectRegistryError, match="ownership"):
            await resolve_owner(tmp_path, record, local_project=None)


@pytest.mark.anyio
async def test_local_legacy_record_can_imply_project(tmp_path: Path) -> None:
    assert await resolve_owner(tmp_path, {}, local_project="alpha") == "alpha"


@pytest.mark.anyio
async def test_foreign_change_ownership_is_refused_without_mutation(
    tmp_path: Path,
) -> None:
    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await anyio.Path(shared).mkdir()
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", tmp_path / "beta")
    record = shared / "changes" / "foreign"
    await anyio.Path(record).mkdir(parents=True)
    status = anyio.Path(record / "status.json")
    await status.write_text(json.dumps({"project": "beta"}))
    with pytest.raises(ProjectRegistryError, match="belongs to"):
        await require_change_owner(project, record)
    assert json.loads(await status.read_text()) == {"project": "beta"}


@pytest.mark.anyio
async def test_paused_change_uses_saved_project_ownership(tmp_path: Path) -> None:
    project, shared = tmp_path / "alpha", tmp_path / "shared"
    await (anyio.Path(project) / ".specle").mkdir(parents=True)
    await anyio.Path(shared).mkdir()
    await (anyio.Path(project) / ".specle" / "specle.dir").write_text(str(shared))
    await register_project(shared, "alpha", project)
    await register_project(shared, "beta", tmp_path / "beta")
    record = anyio.Path(shared / "changes" / "paused")
    await record.mkdir(parents=True)
    await (record / ".paused.json").write_text(
        json.dumps({"saved_status": {"project": "beta"}})
    )
    await (record / "status.json").write_text(json.dumps({"project": "alpha"}))
    with pytest.raises(ProjectRegistryError, match="belongs to project beta"):
        await require_change_owner(project, Path(record))


@pytest.mark.anyio
async def test_two_project_shared_control_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.main import main
    from specle.session_registry import register_session
    from specle.shared_control import connect_shared_control, prepare_shared_control

    alpha, beta, shared = (tmp_path / name for name in ("alpha", "beta", "shared"))
    for project in (alpha, beta):
        await anyio.run_process(["git", "init", "-q", str(project)])
        await prepare_shared_control(project, shared)
        await connect_shared_control(project, shared)
    for name in ("alpha", "beta"):
        record = anyio.Path(shared / "changes" / f"{name}-change")
        await record.mkdir()
        await (record / "status.json").write_text(
            json.dumps(
                {
                    "$schema": "specle://schemas/change-status/1.0",
                    "project": name,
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
    await register_session(
        beta, {"spec": "beta-change", "branch": "main", "worktree": str(beta)}
    )
    monkeypatch.chdir(alpha)
    await main(["list", "--json"])
    assert [
        item["name"] for item in json.loads(capsys.readouterr().out)["changes"]
    ] == ["alpha-change"]
    await main(["list", "--all", "--json"])
    assert {
        item["project"] for item in json.loads(capsys.readouterr().out)["changes"]
    } == {"alpha", "beta"}
    await (anyio.Path(beta) / ".specle" / "current-change").write_text("alpha-change\n")
    with pytest.raises(SystemExit, match="selected"):
        await main(["rename", "alpha-change", "renamed"])
    assert await anyio.Path(shared / "changes" / "alpha-change").is_dir()
