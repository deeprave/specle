"""Exercise marker reporting alongside Git preservation and recovery."""

import json
from pathlib import Path

import anyio
import pytest

from specle.main import main


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def git(root: Path, *args: str) -> str:
    result = await anyio.run_process(["git", "-C", str(root), *args])
    return result.stdout.decode().strip()


@pytest.mark.anyio
async def test_pause_status_uses_external_control_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.change_record import ChangeRecord

    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    workspace = anyio.Path(tmp_path / "workspace")
    control = anyio.Path(tmp_path / "control")
    directory = control / "changes" / "example"
    await workspace.mkdir()
    await directory.mkdir(parents=True)
    await git(Path(control), "init", "-q")
    await git(Path(control), "config", "user.name", "Specle Test")
    await git(Path(control), "config", "user.email", "specle@example.invalid")
    await git(Path(control), "config", "commit.gpgsign", "false")
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
        "status": "building",
        "created_at": 1,
        "activated_at": 1,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    await (directory / "status.json").write_text(json.dumps(status))
    await git(Path(control), "add", "changes")
    await git(Path(control), "commit", "-qm", "saved status")
    await git(Path(workspace), "init", "-q")
    await git(Path(workspace), "config", "user.name", "Specle Test")
    await git(Path(workspace), "config", "user.email", "specle@example.invalid")
    await git(Path(workspace), "config", "commit.gpgsign", "false")
    await git(Path(workspace), "commit", "-qm", "worktree", "--allow-empty")
    head = await git(Path(workspace), "rev-parse", "HEAD")
    await git(Path(workspace), "update-ref", "refs/specle/pause/example", head)
    marker = {
        "$schema": "specle://schemas/pause-marker/1.0",
        "spec": "example",
        "suspended": True,
        "lifecycle_status": "building",
        "sidecars": [],
        "worktree": str(workspace),
        "branch": "feature/example",
        "pause_base": head,
        "head": head,
        "phase": "ready",
        "stash_ref": "refs/specle/pause/example",
        "saved_status": status,
    }
    await (directory / ".paused.json").write_text(json.dumps(marker))
    await (directory / "status.json").write_text(
        json.dumps({**status, "status": "defined"})
    )

    saved, error = await ChangeRecord(
        "example", Path(directory), False, root=Path(workspace)
    ).status()
    assert error is None
    assert saved is not None and saved["status"] == "building"


@pytest.mark.anyio
@pytest.mark.parametrize("default_has_status", [False, True])
async def test_clean_feature_branch_pause_uses_recorded_head_for_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    default_has_status: bool,
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await git(tmp_path, "config", "commit.gpgsign", "false")
    await git(tmp_path, "config", "core.hooksPath", "/dev/null")
    specle = root / ".specle"
    await specle.mkdir()
    source_ignore = anyio.Path(__file__).parents[1] / ".specle" / ".gitignore"
    await (specle / ".gitignore").write_text(await source_ignore.read_text())
    directory = specle / "changes" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
        "status": "building",
        "created_at": 1,
        "activated_at": 1,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    if default_has_status:
        await (directory / "status.json").write_text(
            json.dumps({**status, "status": "defined"})
        )
    await git(tmp_path, "add", ".specle")
    await git(tmp_path, "commit", "-qm", "baseline")
    await git(tmp_path, "switch", "-qc", "feature/example")
    await (directory / "status.json").write_text(json.dumps(status))
    await git(tmp_path, "add", ".specle/changes/example/status.json")
    await git(tmp_path, "commit", "-qm", "start change")
    head = await git(tmp_path, "rev-parse", "HEAD")
    marker = {
        "$schema": "specle://schemas/pause-marker/1.0",
        "spec": "example",
        "suspended": True,
        "lifecycle_status": "building",
        "sidecars": [],
        "worktree": str(tmp_path),
        "branch": "feature/example",
        "pause_base": head,
        "head": head,
        "phase": "ready",
        "stash_ref": None,
    }
    await (directory / ".paused.json").write_text(json.dumps(marker))
    await git(tmp_path, "switch", "-q", "main")
    monkeypatch.chdir(tmp_path)
    await main(["list", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert (row["status"], row["next_action"]) == ("suspended", "activate")
    await main(["change", "--status", "example"])
    assert "suspension: suspended" in capsys.readouterr().out
    if default_has_status:
        assert (
            json.loads(await (directory / "status.json").read_text())["status"]
            == "defined"
        )
    else:
        assert not await (directory / "status.json").exists()


@pytest.mark.anyio
@pytest.mark.parametrize("tracked_status", [False, True])
async def test_pause_marker_survives_protected_work_and_git_recovery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tracked_status: bool,
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await git(tmp_path, "config", "commit.gpgsign", "false")
    await git(tmp_path, "config", "core.hooksPath", "/dev/null")
    specle = root / ".specle"
    directory = specle / "changes" / "example"
    await directory.mkdir(parents=True)
    source_ignore = anyio.Path(__file__).parents[1] / ".specle" / ".gitignore"
    await (specle / ".gitignore").write_text(await source_ignore.read_text())
    status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
        "status": "building",
        "created_at": 1,
        "activated_at": 1,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    if tracked_status:
        await (directory / "status.json").write_text(
            json.dumps({**status, "status": "planned"})
        )
    await (root / "work.txt").write_text("original\n")
    await git(tmp_path, "add", ".")
    await git(tmp_path, "commit", "-qm", "baseline")
    await git(tmp_path, "switch", "-qc", "feature/example")
    await (root / "feature.txt").write_text("committed feature work\n")
    await git(tmp_path, "add", "feature.txt")
    await git(tmp_path, "commit", "-qm", "feature work")
    head = await git(tmp_path, "rev-parse", "HEAD")
    await (directory / "status.json").write_text(json.dumps(status))
    sidecar = specle / "changes" / "repair"
    await sidecar.mkdir()
    sidecar_status = {**status, "kind": "bugfix", "first_build_at": 1}
    restart_spec = "# Repair the defect\n"
    await (sidecar / "status.json").write_text(json.dumps(sidecar_status))
    await (sidecar / "story.md").write_text(restart_spec)
    await (specle / "current-change").write_text("example\n")
    await (specle / "current-sidecars").write_text("repair\n")
    await (root / "work.txt").write_text("changed\n")
    await (root / "new.txt").write_text("new work\n")
    await git(tmp_path, "stash", "push", "-u", "-qm", "example")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/paused/example"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    marker = {
        "$schema": "specle://schemas/pause-marker/1.0",
        "spec": "example",
        "suspended": True,
        "lifecycle_status": "building",
        "sidecars": ["repair"],
        "worktree": str(tmp_path),
        "branch": "feature/example",
        "pause_base": head,
        "head": head,
        "phase": "ready",
        "stash_ref": ref,
    }
    await directory.mkdir(parents=True, exist_ok=True)
    temporary = specle / "test-pause.tmp"
    await temporary.write_text(json.dumps(marker))
    await temporary.rename(directory / ".paused.json")
    await sidecar.mkdir(parents=True, exist_ok=True)
    sidecar_marker = {
        **{key: value for key, value in marker.items() if key != "sidecars"},
        "spec": "repair",
        "change": "example",
        "stash_ref": None,
        "saved_status": sidecar_status,
        "restart_spec": restart_spec,
        "restart_acceptance": "- [ ] **Scenario**: Repair works\n",
    }
    await (sidecar / ".paused.json").write_text(json.dumps(sidecar_marker))
    await (specle / "current-change").unlink()
    await (specle / "current-sidecars").unlink()
    await git(tmp_path, "switch", "-q", "main")
    monkeypatch.chdir(tmp_path)

    await main(["list", "--json"])
    rows = {row["name"]: row for row in json.loads(capsys.readouterr().out)["changes"]}
    row = rows["example"]
    assert (row["status"], row["next_action"]) == ("suspended", "activate")
    assert (rows["repair"]["status"], rows["repair"]["next_action"]) == (
        "suspended",
        "activate",
    )
    await main(["change", "repair"])
    assert capsys.readouterr().out == restart_spec
    await main(["change", "--acceptance", "repair"])
    assert capsys.readouterr().out == "- [ ] **Scenario**: Repair works\n"
    await main(["status"])
    rendered_status = capsys.readouterr().out
    assert "No change in progress" in rendered_status
    assert rendered_status.count("status: suspended | next: activate") == 2
    await main(["change", "--status", "example"])
    rendered = capsys.readouterr().out
    assert "suspension: suspended" in rendered
    assert "next_action: activate" in rendered
    await main(["change", "--list", "example"])
    assert "status.json" in capsys.readouterr().out
    if tracked_status:
        assert (
            json.loads(await (directory / "status.json").read_text())["status"]
            == "planned"
        )
    else:
        assert not await (directory / "status.json").exists()
    assert await git(tmp_path, "status", "--porcelain") == ""

    await (root / "upstream.txt").write_text("new main work\n")
    await git(tmp_path, "add", "upstream.txt")
    await git(tmp_path, "commit", "-qm", "advance main")
    latest_main = await git(tmp_path, "rev-parse", "main")
    await git(tmp_path, "switch", "-q", "feature/example")
    await git(tmp_path, "rebase", "main")
    await git(tmp_path, "stash", "apply", "-q", ref)
    assert await git(tmp_path, "merge-base", "HEAD", "main") == latest_main
    assert await (root / "feature.txt").read_text() == "committed feature work\n"
    assert await (root / "work.txt").read_text() == "changed\n"
    assert await (root / "new.txt").read_text() == "new work\n"
    assert json.loads(await (directory / "status.json").read_text()) == status
    assert json.loads(await (sidecar / "status.json").read_text()) == sidecar_status
    assert json.loads(await (directory / ".paused.json").read_text()) == marker
    await (directory / ".paused.json").unlink()
    await (sidecar / ".paused.json").unlink()
    await (specle / "current-change").write_text("example\n")
    await (specle / "current-sidecars").write_text("repair\n")
    await git(tmp_path, "update-ref", "-d", ref)
    await main(["change"])
    assert capsys.readouterr().out == "example\n  └ repair\n"
