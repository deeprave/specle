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


async def prepare_legacy_rename(root: anyio.Path, old: str, new: str) -> None:
    """Construct recovery evidence produced before paused renames were refused."""
    from specle.rename import _legacy_recovery_references

    changes = root / ".specle" / "changes"
    await (root / ".specle" / "archive").mkdir(parents=True, exist_ok=True)
    await (root / ".specle" / "capability").mkdir(parents=True, exist_ok=True)
    source = changes / old
    async for document in source.glob("*.md"):
        data = await document.read_bytes()
        await document.write_bytes(
            _legacy_recovery_references(data.decode(), old, new).encode()
        )
    async for directory in changes.iterdir():
        marker = directory / ".paused.json"
        if not await marker.is_file():
            continue
        value = json.loads(await marker.read_text())
        if value.get("stash_ref"):
            value.setdefault("pending_renames", []).append({"old": old, "new": new})
        if value.get("spec") == old:
            value["spec"] = new
        await marker.write_text(json.dumps(value))
    await source.rename(changes / new)


@pytest.mark.anyio
@pytest.mark.parametrize("tracked", [False, True])
@pytest.mark.parametrize("conflict", [False, True])
@pytest.mark.parametrize("chained", [False, True])
async def test_rename_paused_change_preserves_protected_ref(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tracked: bool,
    conflict: bool,
    chained: bool,
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await git(tmp_path, "config", "commit.gpgsign", "false")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    await git(tmp_path, "add", ".gitignore")
    old = root / ".specle" / "changes" / "old-change"
    if tracked:
        await old.mkdir(parents=True)
        await (old / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "planned"})
        )
        await (old / "story.md").write_text("baseline for `old-change`\n")
        await (old / "detail[1].md").write_text("baseline\n")
        await git(tmp_path, "add", ".specle")
    await git(tmp_path, "commit", "-qm", "baseline")
    head = await git(tmp_path, "rev-parse", "HEAD")
    await old.mkdir(parents=True, exist_ok=True)
    await (old / "status.json").write_text(
        json.dumps(
            {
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
        )
    )
    await (old / "story.md").write_text("saved work for `old-change`\n")
    if tracked:
        await (old / "detail[1].md").write_text("saved detail\n")
    capability = root / ".specle" / "capability" / "inventory.md"
    await capability.parent.mkdir(parents=True, exist_ok=True)
    await capability.write_text(
        "# Inventory\n\n## Pending changes\n\n### old-change\n\nSee `old-change`.\n"
    )
    await git(tmp_path, "stash", "push", "-u", "-qm", "paused work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/old-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await old.mkdir(parents=True, exist_ok=True)
    await (old / ".paused.json").write_text(
        json.dumps(
            {
                "$schema": "specle://schemas/pause-marker/1.0",
                "spec": "old-change",
                "suspended": True,
                "lifecycle_status": "building",
                "worktree": str(tmp_path),
                "branch": "main",
                "pause_base": head,
                "head": head,
                "phase": "ready",
                "stash_ref": ref,
            }
        )
    )
    monkeypatch.chdir(tmp_path)

    await prepare_legacy_rename(root, "old-change", "new-change")
    if chained:
        await prepare_legacy_rename(root, "new-change", "final-change")
    name = "final-change" if chained else "new-change"
    new = root / ".specle" / "changes" / name

    marker = json.loads(await (new / ".paused.json").read_text())
    assert marker["spec"] == name
    assert await git(tmp_path, "rev-parse", marker["stash_ref"])
    expected = [{"old": "old-change", "new": "new-change"}]
    if chained:
        expected.append({"old": "new-change", "new": "final-change"})
    assert marker["pending_renames"] == expected
    from specle.change_record import ChangeRecord

    saved, error = await ChangeRecord(
        name,
        Path(new),
        False,
        root=tmp_path,
    ).status()
    assert error is None
    assert saved is not None and saved["status"] == "building"
    with pytest.raises(SystemExit):
        await main(["recover-renames", name])
    assert json.loads(await (new / ".paused.json").read_text()) == marker
    with pytest.raises(SystemExit, match="application was not started"):
        await main(["recover-renames", "--applied", "--confirm-path-ownership", name])
    assert json.loads(await (new / ".paused.json").read_text()) == marker
    if conflict:
        await (new / "story.md").write_text("independent work\n")
        with pytest.raises(SystemExit, match="recovery destination changed"):
            await main(["recover-renames", "--apply", name])
        assert (
            json.loads(await (new / ".paused.json").read_text())["rename_recovery"]
            == "applied"
        )
        assert await (new / "story.md").read_text() == "independent work\n"
        recovered_source = (
            root / ".specle" / "changes" / ("new-change" if chained else "old-change")
        )
        assert (
            await (recovered_source / "story.md").read_text()
            == "saved work for `old-change`\n"
        )
        assert await git(tmp_path, "rev-parse", ref) == stash
        if tracked:
            await (new / "story.md").write_text(f"baseline for `{name}`\n")
        else:
            await (new / "story.md").unlink()
        with pytest.raises(SystemExit, match="confirm path ownership"):
            await main(["recover-renames", "--applied", name])
        await main(["recover-renames", "--applied", "--confirm-path-ownership", name])
    else:
        await main(["recover-renames", "--apply", name])
    assert await (new / "story.md").read_text() == f"saved work for `{name}`\n"
    assert json.loads(await (new / "status.json").read_text())["status"] == "building"
    if tracked:
        assert await (new / "detail[1].md").read_text() == "saved detail\n"
    assert f"### {name}" in await capability.read_text()
    assert f"`{name}`" in await capability.read_text()
    assert not await old.exists()
    recovered_marker = json.loads(await (new / ".paused.json").read_text())
    assert "pending_renames" not in recovered_marker
    assert recovered_marker["rename_recovery"] == "complete"
    assert await git(tmp_path, "rev-parse", ref) == stash


@pytest.mark.anyio
async def test_rename_leaves_other_protected_stash_for_user_resolution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    await git(tmp_path, "add", ".gitignore")
    await git(tmp_path, "commit", "-qm", "baseline")
    changes = root / ".specle" / "changes"
    other = changes / "other-change"
    await other.mkdir(parents=True)
    await (other / "status.json").write_text(
        json.dumps(
            {"kind": "feature", "status": "building", "dependencies": ["old-change"]}
        )
    )
    await git(tmp_path, "stash", "push", "-u", "-qm", "other work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/other-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await other.mkdir(parents=True, exist_ok=True)
    await (other / ".paused.json").write_text(
        json.dumps({"spec": "other-change", "stash_ref": ref})
    )
    old = changes / "old-change"
    await old.mkdir()
    await (old / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building"})
    )
    monkeypatch.chdir(tmp_path)

    await main(["rename", "old-change", "new-change"])
    marker = json.loads(await (other / ".paused.json").read_text())
    assert "pending_renames" not in marker
    await git(tmp_path, "stash", "apply", "--quiet", ref)
    status = json.loads(await (other / "status.json").read_text())
    assert status["dependencies"] == ["old-change"]
    assert await git(tmp_path, "rev-parse", ref) == stash


@pytest.mark.anyio
async def test_rename_recovery_preserves_git_crlf_conversion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await git(tmp_path, "config", "core.autocrlf", "true")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    await git(tmp_path, "add", ".gitignore")
    await git(tmp_path, "commit", "-qm", "baseline")
    old = root / ".specle" / "changes" / "old-change"
    await old.mkdir(parents=True)
    await (old / "story.md").write_bytes(b"saved `old-change`\r\n")
    await git(tmp_path, "stash", "push", "-u", "-qm", "paused work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/old-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await old.mkdir(parents=True, exist_ok=True)
    await (old / ".paused.json").write_text(
        json.dumps({"spec": "old-change", "stash_ref": ref})
    )
    monkeypatch.chdir(tmp_path)

    await prepare_legacy_rename(root, "old-change", "new-change")
    await main(["recover-renames", "--apply", "new-change"])
    assert (
        await (root / ".specle" / "changes" / "new-change" / "story.md").read_bytes()
        == b"saved `new-change`\r\n"
    )


@pytest.mark.anyio
async def test_recovery_does_not_move_reused_old_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    changes = root / ".specle" / "changes"
    old = changes / "old-change"
    await old.mkdir(parents=True)
    baseline = json.dumps({"kind": "feature", "status": "building"})
    await (old / "status.json").write_text(baseline)
    await git(tmp_path, "add", ".")
    await git(tmp_path, "commit", "-qm", "baseline")
    other = changes / "other-change"
    await other.mkdir()
    await (other / "status.json").write_text(
        json.dumps(
            {"kind": "feature", "status": "building", "dependencies": ["old-change"]}
        )
    )
    await git(tmp_path, "stash", "push", "-u", "-qm", "other work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/other-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await other.mkdir(parents=True, exist_ok=True)
    await (other / ".paused.json").write_text(
        json.dumps({"spec": "other-change", "stash_ref": ref})
    )
    monkeypatch.chdir(tmp_path)

    await prepare_legacy_rename(root, "old-change", "new-change")
    await old.mkdir()
    await (old / "status.json").write_text(baseline)
    with pytest.raises(SystemExit, match="old.*path|reused"):
        await main(["recover-renames", "--apply", "other-change"])
    assert await (old / "status.json").read_text() == baseline
    assert not await (other / "status.json").exists()
    assert await git(tmp_path, "rev-parse", ref) == stash
    marker_path = other / ".paused.json"
    marker = json.loads(await marker_path.read_text())
    marker["rename_recovery"] = "applying"
    await marker_path.write_text(json.dumps(marker))
    with pytest.raises(SystemExit, match="confirm path ownership"):
        await main(["recover-renames", "--applied", "other-change"])
    with pytest.raises(SystemExit, match="changed or unrelated"):
        await main(
            ["recover-renames", "--applied", "--confirm-path-ownership", "other-change"]
        )
    assert await (old / "status.json").read_text() == baseline
    assert await git(tmp_path, "rev-parse", ref) == stash


@pytest.mark.anyio
async def test_recovery_records_failed_stash_application_without_reapplying(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    await git(tmp_path, "add", ".gitignore")
    await git(tmp_path, "commit", "-qm", "baseline")
    old = root / ".specle" / "changes" / "old-change"
    await old.mkdir(parents=True)
    await (old / "story.md").write_text("saved work\n")
    await (root / "unrelated.txt").write_text("stashed work\n")
    await git(tmp_path, "stash", "push", "-u", "-qm", "paused work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/old-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await old.mkdir(parents=True, exist_ok=True)
    await (old / ".paused.json").write_text(
        json.dumps({"spec": "old-change", "stash_ref": ref})
    )
    monkeypatch.chdir(tmp_path)
    await prepare_legacy_rename(root, "old-change", "new-change")
    await (root / "unrelated.txt").write_text("independent work\n")

    with pytest.raises(SystemExit, match="application failed"):
        await main(["recover-renames", "--apply", "new-change"])
    marker = root / ".specle" / "changes" / "new-change" / ".paused.json"
    assert json.loads(await marker.read_text())["rename_recovery"] == "applying"
    assert await (root / "unrelated.txt").read_text() == "independent work\n"
    assert await git(tmp_path, "rev-parse", ref) == stash
    with pytest.raises(SystemExit, match="already started"):
        await main(["recover-renames", "--apply", "new-change"])


@pytest.mark.anyio
async def test_other_stash_cannot_merge_an_unrelated_old_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    await git(tmp_path, "add", ".gitignore")
    await git(tmp_path, "commit", "-qm", "baseline")
    changes = root / ".specle" / "changes"
    old = changes / "old-change"
    await old.mkdir(parents=True)
    await (old / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building", "created_at": 1})
    )
    await (old / "story.md").write_text("unrelated stashed change\n")
    other = changes / "other-change"
    await other.mkdir()
    await (other / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building"})
    )
    await git(tmp_path, "stash", "push", "-u", "-qm", "other work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/other-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await other.mkdir(parents=True, exist_ok=True)
    await (other / ".paused.json").write_text(
        json.dumps({"spec": "other-change", "stash_ref": ref})
    )
    await old.mkdir(parents=True, exist_ok=True)
    await (old / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building", "created_at": 1})
    )
    monkeypatch.chdir(tmp_path)

    await prepare_legacy_rename(root, "old-change", "new-change")
    with pytest.raises(SystemExit, match="ownership.*another|another.*ownership"):
        await main(["recover-renames", "--apply", "other-change"])
    assert await (old / "story.md").read_text() == "unrelated stashed change\n"
    assert not await (changes / "new-change" / "story.md").exists()
    assert await git(tmp_path, "rev-parse", ref) == stash


@pytest.mark.anyio
@pytest.mark.parametrize("chained", [False, True])
@pytest.mark.parametrize("independent", [False, True])
async def test_recovery_applies_saved_deletion_to_renamed_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, chained: bool, independent: bool
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    old = root / ".specle" / "changes" / "old-change"
    await old.mkdir(parents=True)
    await (old / "story.md").write_text("baseline for `old-change`\n")
    await (old / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building"})
    )
    await git(tmp_path, "add", ".")
    await git(tmp_path, "commit", "-qm", "baseline")
    await (old / "story.md").unlink()
    await git(tmp_path, "stash", "push", "-u", "-qm", "paused work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/old-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await (old / ".paused.json").write_text(
        json.dumps({"spec": "old-change", "stash_ref": ref})
    )
    monkeypatch.chdir(tmp_path)

    await prepare_legacy_rename(root, "old-change", "new-change")
    if chained:
        await prepare_legacy_rename(root, "new-change", "final-change")
    name = "final-change" if chained else "new-change"
    story = root / ".specle" / "changes" / name / "story.md"
    if independent:
        await story.write_text("independent work\n")
        with pytest.raises(SystemExit, match="recovery destination changed"):
            await main(["recover-renames", "--apply", name])
        assert await story.read_text() == "independent work\n"
    else:
        await main(["recover-renames", "--apply", name])
        assert not await story.exists()
    assert await git(tmp_path, "rev-parse", ref) == stash


@pytest.mark.anyio
async def test_other_stash_cannot_delete_unrelated_renamed_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path)
    await git(tmp_path, "init", "-q", "-b", "main")
    await git(tmp_path, "config", "user.name", "Specle Test")
    await git(tmp_path, "config", "user.email", "specle@example.invalid")
    await (root / ".gitignore").write_text(".specle/changes/*/.paused.json\n")
    changes = root / ".specle" / "changes"
    old = changes / "old-change"
    await old.mkdir(parents=True)
    await (old / "story.md").write_text("baseline for `old-change`\n")
    await (old / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building"})
    )
    await git(tmp_path, "add", ".")
    await git(tmp_path, "commit", "-qm", "baseline")
    await (old / "story.md").unlink()
    other = changes / "other-change"
    await other.mkdir()
    await (other / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "building"})
    )
    await git(tmp_path, "stash", "push", "-u", "-qm", "other work")
    stash = await git(tmp_path, "rev-parse", "refs/stash")
    ref = "refs/specle/pause/other-change"
    await git(tmp_path, "update-ref", ref, stash)
    await git(tmp_path, "stash", "drop", "-q")
    await other.mkdir(parents=True, exist_ok=True)
    await (other / ".paused.json").write_text(
        json.dumps({"spec": "other-change", "stash_ref": ref})
    )
    monkeypatch.chdir(tmp_path)
    await prepare_legacy_rename(root, "old-change", "new-change")

    with pytest.raises(SystemExit, match="ownership.*another"):
        await main(["recover-renames", "--apply", "other-change"])
    assert (
        await (changes / "new-change" / "story.md").read_text()
        == "baseline for `new-change`\n"
    )
    assert await git(tmp_path, "rev-parse", ref) == stash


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
