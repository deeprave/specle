import json
import os
from pathlib import Path

import anyio
import pytest

from specle.sync import DeliveryConfig, SyncError, read_delivery_config


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "3")
    for index, (key, value) in enumerate(
        (
            ("user.name", "Tester"),
            ("user.email", "tester@example.invalid"),
            ("commit.gpgsign", "false"),
        )
    ):
        monkeypatch.setenv(f"GIT_CONFIG_KEY_{index}", key)
        monkeypatch.setenv(f"GIT_CONFIG_VALUE_{index}", value)


def _status(kind: str = "change", status: str = "defined") -> str:
    verification = "not-applicable" if kind == "spike" else "not-run"
    return json.dumps(
        {
            "$schema": "specle://schemas/change-status/1.0",
            "kind": kind,
            "status": status,
            "created_at": 1,
            "activated_at": None,
            "progress": {},
            "verification": {"status": verification},
            "review": {"status": verification},
            "delivery": None,
            "relationships": [],
            "dependencies": [],
        }
    )


@pytest.mark.anyio
async def test_pr_repository_uses_remote_push_url(tmp_path: Path) -> None:
    from specle.sync import _remote_repository

    await _git(tmp_path, "init", "-q")
    await _git(
        tmp_path, "remote", "add", "origin", "https://github.com/example/fetch.git"
    )
    await _git(
        tmp_path,
        "remote",
        "set-url",
        "--push",
        "origin",
        "git@github.com:example/push.git",
    )
    assert await _remote_repository(tmp_path, "origin") == "example/push"


@pytest.mark.anyio
async def test_delivery_config_supports_local_and_upstream_models(
    tmp_path: Path,
) -> None:
    config = anyio.Path(tmp_path) / ".agents" / "project" / "delivery.json"
    await config.parent.mkdir(parents=True)
    await config.write_text(
        json.dumps(
            {"model": "upstream-branch", "target_branch": "main", "remote": "origin"}
        )
    )
    delivery = await read_delivery_config(tmp_path)
    assert delivery.branch_prefix == "sync"
    assert (delivery.model, delivery.target_branch, delivery.remote) == (
        "upstream-branch",
        "main",
        "origin",
    )
    await config.write_text(json.dumps({"model": "local", "target_branch": "trunk"}))
    assert (await read_delivery_config(tmp_path)).model == "local"
    await config.write_text(
        json.dumps(
            {
                "model": "local-branch",
                "target_branch": "trunk",
                "push_after_merge": True,
            }
        )
    )
    with pytest.raises(SyncError, match="remote"):
        await read_delivery_config(tmp_path)


async def _git(root: Path, *args: str) -> None:
    await anyio.run_process(["git", "-C", str(root), *args])


async def _fake_gh(root: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    bin_dir = anyio.Path(root) / "bin"
    await bin_dir.mkdir()
    executable = bin_dir / "gh"
    await executable.write_text(script)
    await executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.anyio
async def test_preview_finds_archive_move_and_untracked_spec(tmp_path: Path) -> None:
    from specle.sync import discover_inventory

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    old = anyio.Path(tmp_path) / ".specle" / "specs" / "fix-one"
    await old.mkdir(parents=True)
    await (old / "status.json").write_text("{}")
    await _git(tmp_path, "add", ".")
    await _git(tmp_path, "-c", "commit.gpgsign=false", "commit", "-qm", "base")
    archive = anyio.Path(tmp_path) / ".specle" / "archive" / "fix-one"
    await archive.parent.mkdir(parents=True)
    await old.rename(archive)
    other = anyio.Path(tmp_path) / ".specle" / "specs" / "new-work"
    await other.mkdir(parents=True)
    await (other / "spec.md").write_text("new")
    before = await (anyio.Path(tmp_path) / ".git" / "index").read_bytes()
    result = await discover_inventory(tmp_path)
    assert {item.spec for item in result} == {"fix-one", "new-work"}
    assert any(
        item.spec == "fix-one" and item.operation == "archive" for item in result
    )
    assert {
        item.spec for item in await discover_inventory(tmp_path, name="fix-one")
    } == {"fix-one"}
    assert await (anyio.Path(tmp_path) / ".git" / "index").read_bytes() == before
    await _git(
        tmp_path, "add", "-A", "--", ".specle/specs/fix-one", ".specle/archive/fix-one"
    )
    staged = await discover_inventory(tmp_path, name="fix-one")
    assert any(item.operation == "archive" for item in staged)


@pytest.mark.anyio
async def test_local_sync_commits_inventory_without_staged_unrelated_work(
    tmp_path: Path,
) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    root = anyio.Path(tmp_path)
    await (root / "unrelated.txt").write_text("base")
    await (root / "unstaged.txt").write_text("base")
    await _git(tmp_path, "add", ".")
    await _git(tmp_path, "commit", "-qm", "base")
    await (root / "unrelated.txt").write_text("staged")
    await _git(tmp_path, "add", "unrelated.txt")
    await (root / "unstaged.txt").write_text("local edit")
    await (root / "untracked.txt").write_text("private work")
    spec = root / ".specle" / "specs" / "new-work"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("change", "defined"))
    await (spec / "spec.md").write_text("brief")
    await perform_sync(tmp_path, DeliveryConfig("local", "trunk", None, False))
    result = await anyio.run_process(
        ["git", "-C", str(tmp_path), "diff", "--cached", "--name-only"]
    )
    assert result.stdout.decode().strip() == "unrelated.txt"
    assert await (root / "unstaged.txt").read_text() == "local edit"
    assert await (root / "untracked.txt").read_text() == "private work"
    result = await anyio.run_process(
        ["git", "-C", str(tmp_path), "show", "--pretty=format:", "--name-only", "HEAD"]
    )
    assert set(result.stdout.decode().splitlines()) == {
        ".specle/specs/new-work/spec.md",
        ".specle/specs/new-work/status.json",
    }


@pytest.mark.anyio
async def test_local_branch_sync_delivers_archive_move(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    root = anyio.Path(tmp_path)
    old = root / ".specle" / "specs" / "fixed"
    await old.mkdir(parents=True)
    await (old / "status.json").write_text(_status("bugfix", "defined"))
    await _git(tmp_path, "add", ".")
    await _git(tmp_path, "commit", "-qm", "base")
    archive = root / ".specle" / "archive" / "fixed"
    await archive.parent.mkdir(parents=True)
    await old.rename(archive)
    status = json.loads(await (archive / "status.json").read_text())
    status["status"] = "cancelled"
    await (archive / "status.json").write_text(json.dumps(status))
    await _git(
        tmp_path, "add", "-A", "--", ".specle/specs/fixed", ".specle/archive/fixed"
    )
    result = await perform_sync(
        tmp_path, DeliveryConfig("local-branch", "trunk", None, False)
    )
    assert "Merged" in result
    output = await anyio.run_process(
        [
            "git",
            "-C",
            str(tmp_path),
            "show",
            "--pretty=format:",
            "--name-status",
            "HEAD",
        ]
    )
    assert ".specle/archive/fixed/status.json" in output.stdout.decode()
    assert (
        await anyio.run_process(
            ["git", "-C", str(tmp_path), "branch", "--show-current"]
        )
    ).stdout.decode().strip() == "trunk"
    names = await anyio.run_process(
        ["git", "-C", str(tmp_path), "branch", "--format=%(refname:short)"]
    )
    branch = next(
        name
        for name in names.stdout.decode().splitlines()
        if name.startswith("sync/specle-sync-")
    )
    assert len(branch.removeprefix("sync/specle-sync-")) == 32


@pytest.mark.anyio
async def test_active_selection_blocks_sync_without_mutation(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    root = anyio.Path(tmp_path)
    await (root / ".specle").mkdir()
    await (root / ".specle" / "current-change").write_text("active\n")
    with pytest.raises(SyncError, match="spec state is invalid|active"):
        await perform_sync(tmp_path, DeliveryConfig("local", "trunk", None, False))
    assert await (root / ".specle" / "current-change").read_text() == "active\n"


@pytest.mark.anyio
async def test_sync_reports_inventory_merge_conflicts(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    spec = anyio.Path(tmp_path) / ".specle" / "specs" / "example"
    await spec.mkdir(parents=True)
    await (spec / "spec.md").write_text("base\n")
    await _git(tmp_path, "add", ".")
    await _git(tmp_path, "commit", "-qm", "base")
    await _git(tmp_path, "switch", "-qc", "other")
    await (spec / "spec.md").write_text("other\n")
    await _git(tmp_path, "commit", "-qam", "other")
    await _git(tmp_path, "switch", "trunk")
    await (spec / "spec.md").write_text("local\n")
    await _git(tmp_path, "commit", "-qam", "local")
    await anyio.run_process(["git", "-C", str(tmp_path), "merge", "other"], check=False)
    with pytest.raises(SyncError, match="unresolved conflicts"):
        await perform_sync(tmp_path, DeliveryConfig("local", "trunk", None, False))


@pytest.mark.anyio
async def test_sync_requires_default_branch_before_delivery(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "feature")
    with pytest.raises(SyncError, match="Current branch must be trunk"):
        await perform_sync(tmp_path, DeliveryConfig("local", "trunk", None, False))


@pytest.mark.anyio
async def test_shared_upstream_pushes_inventory_only(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(remote)]
    )
    await anyio.run_process(["git", "clone", "-q", str(remote), str(repo)])
    root = anyio.Path(repo)
    await (root / "other").write_text("base")
    await _git(repo, "add", ".")
    await _git(repo, "commit", "-qm", "base")
    await _git(repo, "push", "-qu", "origin", "trunk")
    await (root / "other").write_text("staged")
    await _git(repo, "add", "other")
    spec = root / ".specle" / "specs" / "feature-one"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("change", "defined"))
    result = await perform_sync(
        repo, DeliveryConfig("upstream-shared", "trunk", "origin", False)
    )
    assert "pushed" in result
    remote_files = await anyio.run_process(
        [
            "git",
            "--git-dir",
            str(remote),
            "show",
            "--pretty=format:",
            "--name-only",
            "trunk",
        ]
    )
    assert (
        remote_files.stdout.decode().strip() == ".specle/specs/feature-one/status.json"
    )
    staged = await anyio.run_process(
        ["git", "-C", str(repo), "diff", "--cached", "--name-only"]
    )
    assert staged.stdout.decode().strip() == "other"


@pytest.mark.anyio
@pytest.mark.parametrize("auto_merge_available", [True, False])
async def test_branch_delivery_pushes_isolated_inventory_and_opens_pr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, auto_merge_available: bool
) -> None:

    from specle.sync import perform_sync

    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(remote)]
    )
    await anyio.run_process(["git", "clone", "-q", str(remote), str(repo)])
    root = anyio.Path(repo)
    await (root / "other").write_text("base")
    await _git(repo, "add", ".")
    await _git(repo, "commit", "-qm", "base")
    await _git(repo, "push", "-qu", "origin", "trunk")
    await (root / "other").write_text("staged")
    await _git(repo, "add", "other")
    spec = root / ".specle" / "specs" / "feature-one"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("change", "defined"))
    await _fake_gh(
        tmp_path,
        monkeypatch,
        '#!/bin/sh\nprintf "%s\\n" "$*" >> "$GH_LOG"\n'
        'if [ "$1 $2" = "pr merge" ] && [ "$AUTO_MERGE_AVAILABLE" = "no" ]; then echo "auto-merge unavailable" >&2; exit 1; fi\n'
        'printf "https://example.test/pull/1\\n"\n',
    )
    monkeypatch.setenv("GH_LOG", str(tmp_path / "gh.log"))
    monkeypatch.setenv("AUTO_MERGE_AVAILABLE", "yes" if auto_merge_available else "no")
    result = await perform_sync(
        repo,
        DeliveryConfig(
            "upstream-branch", "trunk", "origin", False, "maintenance", "squash"
        ),
    )
    assert "https://example.test/pull/1" in result
    assert ("auto-merge requested" in result) == auto_merge_available
    if not auto_merge_available:
        assert "auto-merge unavailable" in result
    branch = (
        (await anyio.run_process(["git", "-C", str(repo), "branch", "--show-current"]))
        .stdout.decode()
        .strip()
    )
    assert branch.startswith("maintenance/specle-sync-")
    assert "--squash" in await (anyio.Path(tmp_path) / "gh.log").read_text()
    pushed = await anyio.run_process(
        [
            "git",
            "--git-dir",
            str(remote),
            "show",
            "--pretty=format:",
            "--name-only",
            branch,
        ]
    )
    assert pushed.stdout.decode().strip() == ".specle/specs/feature-one/status.json"
    staged = await anyio.run_process(
        ["git", "-C", str(repo), "diff", "--cached", "--name-only"]
    )
    assert staged.stdout.decode().strip() == "other"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "args",
    [
        ["sync", "--check", "--dry-run"],
        ["sync", "--check", "--spec", "example"],
        ["sync", "--check", "--spec", ""],
        ["sync", "--spec", "example"],
        ["sync", "--spec", ""],
    ],
)
async def test_sync_rejects_invalid_argument_combinations(args: list[str]) -> None:
    from specle.main import main

    with pytest.raises(SystemExit) as error:
        await main(args)
    assert error.value.code == 2


@pytest.mark.anyio
async def test_cli_dry_run_is_available_while_a_spec_is_selected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.main import main

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    root = anyio.Path(tmp_path)
    config = root / ".agents" / "project"
    await config.mkdir(parents=True)
    await (config / "delivery.json").write_text(
        json.dumps({"model": "local", "target_branch": "trunk"})
    )
    spec = root / ".specle" / "specs" / "investigate"
    await spec.mkdir(parents=True)
    await (spec / "spec.md").write_text("brief")
    await (root / ".specle" / "current-change").write_text("other\n")
    monkeypatch.chdir(tmp_path)
    await main(["sync", "--dry-run", "--spec", "investigate"])
    output = capsys.readouterr().out
    assert ".specle/specs/investigate/spec.md" in output
    assert "Dry run: no changes made." in output
    assert "Delivery blocked:" in output
    assert await (root / ".specle" / "current-change").read_text() == "other\n"


@pytest.mark.anyio
async def test_invalid_delivery_model_has_an_actionable_error(tmp_path: Path) -> None:
    config = anyio.Path(tmp_path) / ".agents" / "project" / "delivery.json"
    await config.parent.mkdir(parents=True)
    await config.write_text(json.dumps({"model": []}))
    with pytest.raises(SyncError, match="Invalid delivery model"):
        await read_delivery_config(tmp_path)


@pytest.mark.anyio
async def test_sync_includes_inventory_without_inspecting_record_status(
    tmp_path: Path,
) -> None:
    from specle.sync import perform_sync

    await _git(tmp_path, "init", "-q", "-b", "trunk")
    await (anyio.Path(tmp_path) / "base").write_text("base")
    await _git(tmp_path, "add", "base")
    await _git(tmp_path, "commit", "-qm", "base")
    spec = anyio.Path(tmp_path) / ".specle" / "specs" / "investigate"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("spike", "spiking"))
    extra = anyio.Path(tmp_path) / ".specle" / "archive" / "unusual_name"
    await extra.mkdir(parents=True)
    await (extra / "notes.md").write_text("notes")
    await (anyio.Path(tmp_path) / ".specle" / "specs" / "inventory.txt").write_text(
        "inventory"
    )
    assert "Committed" in await perform_sync(
        tmp_path, DeliveryConfig("local", "trunk", None, False)
    )
    output = await anyio.run_process(
        ["git", "-C", str(tmp_path), "show", "--pretty=format:", "--name-only", "HEAD"]
    )
    assert set(output.stdout.decode().splitlines()) == {
        ".specle/specs/investigate/status.json",
        ".specle/specs/inventory.txt",
        ".specle/archive/unusual_name/notes.md",
    }


@pytest.mark.anyio
async def test_local_branch_can_push_merged_target(tmp_path: Path) -> None:
    from specle.sync import perform_sync

    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(remote)]
    )
    await anyio.run_process(["git", "clone", "-q", str(remote), str(repo)])
    root = anyio.Path(repo)
    await (root / "readme").write_text("base")
    await _git(repo, "add", ".")
    await _git(repo, "commit", "-qm", "base")
    await _git(repo, "push", "-qu", "origin", "trunk")
    spec = root / ".specle" / "specs" / "feature-one"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("change", "defined"))
    await perform_sync(repo, DeliveryConfig("local-branch", "trunk", "origin", True))
    remote_files = await anyio.run_process(
        [
            "git",
            "--git-dir",
            str(remote),
            "show",
            "--pretty=format:",
            "--name-only",
            "trunk",
        ]
    )
    assert (
        remote_files.stdout.decode().strip() == ".specle/specs/feature-one/status.json"
    )


@pytest.mark.anyio
async def test_branch_delivery_preserves_commit_after_pr_creation_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    from specle.sync import perform_sync

    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(remote)]
    )
    await anyio.run_process(["git", "clone", "-q", str(remote), str(repo)])
    root = anyio.Path(repo)
    await (root / "base").write_text("base")
    await _git(repo, "add", ".")
    await _git(repo, "commit", "-qm", "base")
    await _git(repo, "push", "-qu", "origin", "trunk")
    spec = root / ".specle" / "specs" / "feature-one"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(_status("change", "defined"))
    await _fake_gh(
        tmp_path,
        monkeypatch,
        """#!/bin/sh
if [ "$1" = "--version" ]; then exit 0; fi
if [ "$1 $2" = "pr view" ]; then echo 'no pull requests found' >&2; exit 1; fi
if [ "$1 $2" = "pr create" ]; then
    if [ ! -f "$GH_ATTEMPT_FILE" ]; then touch "$GH_ATTEMPT_FILE"; echo unavailable >&2; exit 1; fi
    echo https://example.test/pull/1
fi
""",
    )
    monkeypatch.setenv("GH_ATTEMPT_FILE", str(tmp_path / "attempt"))
    config = DeliveryConfig("upstream-branch", "trunk", "origin", False)
    with pytest.raises(SyncError, match="PR creation failed"):
        await perform_sync(repo, config)
    branch = (
        (await anyio.run_process(["git", "-C", str(repo), "branch", "--show-current"]))
        .stdout.decode()
        .strip()
    )
    result = await anyio.run_process(
        ["git", "-C", str(repo), "show", "--pretty=format:", "--name-only", branch]
    )
    assert result.stdout.decode().strip() == ".specle/specs/feature-one/status.json"


@pytest.mark.anyio
async def test_delivery_config_accepts_optional_branch_and_merge_settings(
    tmp_path: Path,
) -> None:
    config = anyio.Path(tmp_path) / ".agents" / "project" / "delivery.json"
    await config.parent.mkdir(parents=True)
    await config.write_text(
        json.dumps(
            {
                "model": "upstream-branch",
                "target_branch": "main",
                "remote": "origin",
                "branch_prefix": "maintenance",
                "merge_method": "squash",
            }
        )
    )
    parsed = await read_delivery_config(tmp_path)
    assert parsed.branch_prefix == "maintenance"
    assert parsed.merge_method == "squash"
    await config.write_text(
        json.dumps(
            {
                "model": "upstream-branch",
                "target_branch": "main",
                "remote": "origin",
                "merge_method": "unknown",
            }
        )
    )
    with pytest.raises(SyncError, match="merge_method"):
        await read_delivery_config(tmp_path)


@pytest.mark.anyio
async def test_sidecar_cleanup_preserves_registry_if_replacement_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.sync import _require_idle

    root = anyio.Path(tmp_path) / ".specle"
    await (root / "specs" / "active").mkdir(parents=True)
    registry = root / "current-sidecars"
    await registry.write_text("gone\nactive\n")

    async def fail_replace(self: anyio.Path, target: object) -> None:
        raise OSError("replacement failed")

    monkeypatch.setattr(anyio.Path, "replace", fail_replace)
    with pytest.raises(SyncError, match="sidecar registry"):
        await _require_idle(tmp_path, cleanup=True)
    assert await registry.read_text() == "gone\nactive\n"


@pytest.mark.anyio
async def test_sync_prunes_missing_sidecars_but_retains_existing_entries(
    tmp_path: Path,
) -> None:
    from specle.sync import _require_idle

    root = anyio.Path(tmp_path) / ".specle"
    await (root / "specs" / "active").mkdir(parents=True)
    registry = root / "current-sidecars"
    await registry.write_text("gone\nactive\n")
    with pytest.raises(SyncError, match="gone.*(?s:.*)active"):
        await _require_idle(tmp_path, cleanup=True)
    assert await registry.read_text() == "active\n"


@pytest.mark.anyio
async def test_sync_dry_run_keeps_missing_sidecar_entries(tmp_path: Path) -> None:
    from specle.sync import describe_availability

    root = anyio.Path(tmp_path) / ".specle"
    await root.mkdir()
    registry = root / "current-sidecars"
    await registry.write_text("gone\n")
    await describe_availability(tmp_path)
    assert await registry.read_text() == "gone\n"


@pytest.mark.anyio
async def test_sync_check_blocks_active_spec_before_pr_inspection(
    tmp_path: Path,
) -> None:
    from specle.sync import check_delivery

    root = anyio.Path(tmp_path) / ".specle"
    await root.mkdir()
    await (root / "current-change").write_text("active\n")
    with pytest.raises(SyncError, match="active"):
        await check_delivery(tmp_path)


@pytest.mark.anyio
async def test_pr_record_write_preserves_existing_record_on_replace_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.sync import _record_pr

    specle = anyio.Path(tmp_path) / ".specle"
    await specle.mkdir()
    await (specle / ".gitignore").write_text("/sync.json\n")
    record = specle / "sync.json"
    await record.write_text('{"existing": true}\n')

    async def fail_replace(self: anyio.Path, target: object) -> None:
        raise OSError("replacement failed")

    monkeypatch.setattr(anyio.Path, "replace", fail_replace)
    with pytest.raises(OSError, match="replacement failed"):
        await _record_pr(
            tmp_path,
            DeliveryConfig("upstream-branch", "trunk", "origin", False),
            "sync/example",
            "https://example.test/1",
            "example/repo",
        )
    assert await record.read_text() == '{"existing": true}\n'


@pytest.mark.anyio
async def test_sync_record_omits_credentials_and_rejects_changed_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    from specle.sync import _record_pr, check_delivery

    await _git(tmp_path, "init", "-q")
    await _git(
        tmp_path,
        "remote",
        "add",
        "origin",
        "https://example:secret@github.com/example/first.git",
    )
    await _record_pr(
        tmp_path,
        DeliveryConfig("upstream-branch", "main", "origin", False),
        "sync/test",
        "https://github.com/example/first/pull/1",
        "example/first",
    )
    record = await (anyio.Path(tmp_path) / ".specle" / "sync.json").read_text()
    assert "secret" not in record
    await _fake_gh(tmp_path, monkeypatch, "#!/bin/sh\necho MERGED\n")
    await _git(
        tmp_path,
        "remote",
        "set-url",
        "--push",
        "origin",
        "https://github.com/example/second.git",
    )
    with pytest.raises(SyncError, match="push destination"):
        await check_delivery(tmp_path)


@pytest.mark.anyio
async def test_check_finalises_merged_pr_and_preserves_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    from specle.sync import check_delivery, perform_sync

    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    push_remote = tmp_path / "push.git"
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(remote)]
    )
    await anyio.run_process(["git", "clone", "-q", str(remote), str(repo)])
    root = anyio.Path(repo)
    await (root / "other").write_text("base")
    await _git(repo, "add", "other")
    await _git(repo, "commit", "-qm", "base")
    await _git(repo, "push", "-qu", "origin", "trunk")
    await anyio.run_process(
        ["git", "init", "--bare", "-q", "--initial-branch=trunk", str(push_remote)]
    )
    await _git(repo, "push", str(push_remote), "trunk")
    await _git(repo, "remote", "set-url", "--push", "origin", str(push_remote))
    spec = root / ".specle" / "specs" / "example"
    await spec.mkdir(parents=True)
    await (spec / "spec.md").write_text("new spec")
    await _fake_gh(
        tmp_path,
        monkeypatch,
        '#!/bin/sh\nif [ "$1 $2" = "pr view" ]; then cat "$PR_STATE"; else echo https://example.test/pull/1; fi\n',
    )
    state = anyio.Path(tmp_path) / "state"
    await state.write_text("OPEN")
    monkeypatch.setenv("PR_STATE", str(state))
    await perform_sync(
        repo, DeliveryConfig("upstream-branch", "trunk", "origin", False)
    )
    record = root / ".specle" / "sync.json"
    assert await record.exists()
    assert "open" in await check_delivery(repo)
    await state.write_text("CLOSED")
    assert "closed without merging" in await check_delivery(repo)
    await _git(repo, "switch", "trunk")
    await spec.mkdir(parents=True, exist_ok=True)
    await (spec / "spec.md").write_text("new spec")
    assert "PR" in await perform_sync(
        repo, DeliveryConfig("upstream-branch", "trunk", "origin", False)
    )
    await _git(repo, "push", "origin", "HEAD:trunk")
    await state.write_text("MERGED")
    await (root / "other").write_text("staged")
    await _git(repo, "add", "other")
    await (root / "other").write_text("unstaged")
    await (root / "untracked").write_text("private")
    assert "merged" in await check_delivery(repo)
    assert (
        await anyio.run_process(
            ["git", "-C", str(repo), "show", "HEAD:.specle/specs/example/spec.md"]
        )
    ).stdout.decode() == "new spec"
    assert (
        await anyio.run_process(["git", "-C", str(repo), "branch", "--show-current"])
    ).stdout.decode().strip() == "trunk"
    assert (
        await anyio.run_process(["git", "-C", str(repo), "show", ":other"])
    ).stdout.decode() == "staged"
    assert await (root / "other").read_text() == "unstaged"
    assert await (root / "untracked").read_text() == "private"
