"""Synchronise the durable spec inventory using configured Git delivery."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import anyio

from specle.file_reading import read_regular_text
from specle.file_writing import replace_text


class SyncError(ValueError):
    """The inventory cannot be safely synchronised."""


@dataclass(frozen=True, slots=True)
class DeliveryConfig:
    """Machine-readable project delivery settings."""

    model: str
    target_branch: str
    remote: str | None
    push_after_merge: bool
    branch_prefix: str = "sync"
    merge_method: str = "merge"


async def read_delivery_config(root: Path) -> DeliveryConfig:
    """Read explicit delivery settings; do not infer them from Git."""
    path = anyio.Path(root) / ".agents" / "project" / "delivery.json"
    try:
        data = json.loads(await path.read_text())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SyncError(
            "Missing or invalid .agents/project/delivery.json; run onboard"
        ) from error
    if not isinstance(data, dict):
        raise SyncError("Invalid delivery configuration")
    model = data.get("model")
    if not isinstance(model, str) or model not in {
        "local",
        "local-branch",
        "upstream-shared",
        "upstream-branch",
    }:
        raise SyncError("Invalid delivery model in delivery.json")
    target = data.get("target_branch")
    remote = data.get("remote")
    push = data.get("push_after_merge", False)
    prefix = data.get("branch_prefix", "sync")
    merge = data.get("merge_method", "merge")
    if (
        not isinstance(prefix, str)
        or not prefix
        or prefix.startswith("-")
        or any(not c.isprintable() or c.isspace() for c in prefix)
    ):
        raise SyncError("Invalid branch_prefix in delivery.json")
    if not isinstance(merge, str) or merge not in {"merge", "squash", "rebase"}:
        raise SyncError("Invalid merge_method in delivery.json")
    if not isinstance(push, bool) or (push and model != "local-branch"):
        raise SyncError("Invalid push_after_merge in delivery.json")
    if not isinstance(target, str) or not target.strip():
        raise SyncError("Delivery configuration requires target_branch")
    if (model.startswith("upstream-") or push) and (
        not isinstance(remote, str) or not remote.strip()
    ):
        raise SyncError("Delivery configuration requires remote")
    if remote is not None and (not isinstance(remote, str) or not remote.strip()):
        raise SyncError("Invalid remote in delivery.json")
    return DeliveryConfig(model, target, remote, push, prefix, merge)


@dataclass(frozen=True, slots=True)
class InventoryChange:
    """One pending inventory path or archive move."""

    spec: str
    operation: str
    paths: tuple[str, ...]
    status: str


async def _git(root: Path, *args: str, check: bool = True) -> bytes:
    try:
        result = await anyio.run_process(
            ["git", "--no-optional-locks", "-C", str(root), *args], check=False
        )
    except OSError as error:
        raise SyncError(f"Unable to run Git: {error}") from error
    if check and result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise SyncError(f"Git {args[0]} failed: {detail}")
    return result.stdout


async def discover_inventory(
    root: Path, *, name: str | None = None
) -> tuple[InventoryChange, ...]:
    """Inspect tracked and untracked inventory without refreshing the index."""
    from specle.change_state import is_change_name

    if name is not None and not is_change_name(name):
        raise SyncError("Invalid spec name")
    raw = await _git(
        root,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
        "--",
        ".specle/specs",
        ".specle/archive",
    )
    entries = iter(raw.split(b"\0"))
    changes: list[InventoryChange] = []
    for entry in entries:
        if not entry:
            continue
        status = entry[:2].decode("ascii")
        path = entry[3:].decode("utf-8", errors="surrogateescape")
        paths = [path]
        if "R" in status or "C" in status:
            source = next(entries, b"").decode("utf-8", errors="surrogateescape")
            paths.append(source)
        parts = path.split("/")
        if (
            len(parts) < 3
            or parts[0] != ".specle"
            or parts[1] not in {"specs", "archive"}
        ):
            continue
        spec = parts[2]
        if name is not None and spec != name:
            continue
        operation = (
            "added"
            if status == "??" or "A" in status
            else "removed"
            if "D" in status
            else "changed"
        )
        if (
            "R" in status
            and len(paths) == 2
            and paths[0].startswith(f".specle/archive/{spec}/")
            and paths[1].startswith(f".specle/specs/{spec}/")
        ):
            operation = "archive"
        changes.append(InventoryChange(spec, operation, tuple(paths), status))
    archived = {
        x.spec
        for x in changes
        if any(p.startswith(".specle/archive/") for p in x.paths)
    }
    removed = {
        x.spec
        for x in changes
        if x.operation == "removed"
        and any(p.startswith(".specle/specs/") for p in x.paths)
    }
    return tuple(
        InventoryChange(
            x.spec,
            "archive" if x.spec in archived & removed else x.operation,
            x.paths,
            x.status,
        )
        for x in changes
    )


async def _require_idle(root: Path, *, cleanup: bool = False) -> str:
    from specle.change_state import is_change_name, read_sidecar_registry

    specle = anyio.Path(root) / ".specle"
    try:
        selected = await read_regular_text(specle / "current-change")
    except FileNotFoundError:
        selected = ""
    except (OSError, UnicodeDecodeError) as error:
        raise SyncError("Cannot read worktree selection: current-change") from error
    if selected.strip():
        raise SyncError("Cannot synchronise while a spec or sidecar is active")

    path = specle / "current-sidecars"
    try:
        contents = await read_sidecar_registry(root)
    except FileNotFoundError:
        return ""
    except (OSError, UnicodeDecodeError) as error:
        raise SyncError("Cannot read worktree selection: current-sidecars") from error

    retained = []
    missing = []
    for name in contents.splitlines():
        if not is_change_name(name):
            raise SyncError("Cannot synchronise: invalid sidecar registry entry")
        try:
            await (specle / "specs" / name).stat()
        except FileNotFoundError:
            missing.append(name)
        except OSError as error:
            raise SyncError("Cannot inspect sidecar registry entry") from error
        else:
            retained.append(name)
    notice = ""
    if missing and cleanup:
        try:
            await replace_text(path, "".join(f"{name}\n" for name in retained))
        except OSError as error:
            raise SyncError("Cannot update sidecar registry") from error
        notice = "Removed missing sidecar registrations: " + ", ".join(missing)
    if retained:
        raise SyncError(
            "\n".join(
                filter(
                    None,
                    (notice, "Cannot synchronise while a spec or sidecar is active"),
                )
            )
        )
    if missing and not cleanup:
        raise SyncError(
            "Missing sidecar registrations will be removed during sync: "
            + ", ".join(missing)
        )
    return notice


def _report(notice: str, result: str) -> str:
    return "\n".join(filter(None, (notice, result)))


async def perform_sync(root: Path, config: DeliveryConfig) -> str:
    """Commit the inventory without including unrelated staged work."""
    from uuid import uuid4

    notice = await _require_idle(root, cleanup=True)
    branch = (await _git(root, "branch", "--show-current")).decode().strip()
    if not branch:
        raise SyncError("Cannot synchronise from detached HEAD")
    if branch != config.target_branch:
        raise SyncError(f"Current branch must be {config.target_branch}")
    changes = await discover_inventory(root)
    if not changes:
        return _report(notice, "No inventory changes to synchronise.")
    if any(c.status in {"DD", "AU", "UD", "UA", "DU", "AA", "UU"} for c in changes):
        raise SyncError("Inventory contains unresolved conflicts")
    if any(
        not path.startswith((".specle/specs/", ".specle/archive/"))
        for change in changes
        for path in change.paths
    ):
        raise SyncError("Inventory changes include a path outside the spec inventory")
    if any(
        c.status != "??"
        and c.status[0] not in {" ", "?"}
        and c.status[1] not in {" ", "?"}
        for c in changes
    ):
        raise SyncError(
            "Inventory has both staged and unstaged changes; resolve the overlap first"
        )
    if config.model == "upstream-branch":
        await _github(root, "--version")
    if (
        config.model == "upstream-branch"
        and await (anyio.Path(root) / ".specle" / "sync.json").exists()
    ):
        raise SyncError("A sync PR is already recorded; run specle sync --check")
    if config.model in {"local-branch", "upstream-branch"}:
        new_branch = f"{config.branch_prefix}/specle-sync-{uuid4().hex}"
        await _git(root, "switch", "-c", new_branch)
        branch = new_branch
    paths = sorted({path for change in changes for path in change.paths})
    stage_paths = sorted(
        {
            path
            for change in changes
            if change.status == "??" or change.status[1] != " "
            for path in change.paths
        }
    )
    try:
        if stage_paths:
            await _git(root, "add", "-A", "--", *stage_paths)
        await _git(
            root,
            "commit",
            "--only",
            "-m",
            "chore: synchronise spec inventory",
            "--",
            *paths,
        )
    except SyncError as error:
        raise SyncError(
            f"{error}; inventory may remain staged on branch {branch}"
        ) from error
    if config.model == "local":
        return _report(notice, "Committed spec inventory locally.")
    if config.model == "upstream-shared":
        assert config.remote and config.target_branch
        try:
            await _git(root, "push", config.remote, f"HEAD:{config.target_branch}")
        except SyncError as error:
            raise SyncError(
                f"{error}; inventory committed on {branch}; retry with specle sync --resume {branch}"
            ) from error
        return _report(
            notice,
            f"Committed and pushed spec inventory to {config.remote}/{config.target_branch}.",
        )
    if config.model == "local-branch":
        try:
            await _merge_local_branch(root, config.target_branch, branch)
            if config.push_after_merge:
                assert config.remote
                await _git(root, "push", config.remote, config.target_branch)
        except SyncError as error:
            raise SyncError(
                f"{error}; inventory committed on {branch}; retry with specle sync --resume {branch}"
            ) from error
        return _report(notice, f"Merged spec inventory into {config.target_branch}.")
    assert config.remote
    repo = await _remote_repository(root, config.remote)
    try:
        await _git(root, "push", "-u", config.remote, branch)
    except SyncError as error:
        raise SyncError(
            f"{error}; inventory committed on {branch}; retry with specle sync --resume {branch}"
        ) from error
    try:
        result = await anyio.run_process(
            [
                "gh",
                "pr",
                "create",
                "--repo",
                repo,
                "--base",
                config.target_branch,
                "--head",
                branch,
                "--title",
                "chore: synchronise spec inventory",
                "--body",
                "## Summary\n\nSynchronise pending Specle inventory records.\n\n## Changes\n\nDeliver the selected spec and archive records.\n\n## Impact\n\nUpdate the shared spec inventory.",
            ],
            cwd=root,
            check=False,
        )
    except OSError as error:
        raise SyncError(
            f"Branch {branch} was pushed, but GitHub CLI is unavailable: {error}"
        ) from error
    if result.returncode:
        raise SyncError(
            f"Branch {branch} was pushed, but PR creation failed: {result.stderr.decode(errors='replace').strip()}; retry with specle sync --resume {branch}"
        )
    pr = result.stdout.decode(errors="replace").strip()
    await _record_pr(root, config, branch, pr, repo)
    return _report(notice, await _request_auto_merge(root, config, pr))


async def describe_delivery(config: DeliveryConfig) -> str:
    """Describe configured delivery without running it."""
    if config.model == "local":
        return "Plan: commit inventory locally."
    if config.model == "local-branch":
        extra = f", then push to {config.remote}" if config.push_after_merge else ""
        return f"Plan: commit on a branch, merge into {config.target_branch}{extra}."
    if config.model == "upstream-shared":
        return f"Plan: commit and push to {config.remote}/{config.target_branch}."
    return f"Plan: commit and push a branch to {config.remote}, then open a PR into {config.target_branch} and request auto-{config.merge_method}."


async def _github(root: Path, *args: str) -> bytes:
    try:
        result = await anyio.run_process(["gh", *args], cwd=root, check=False)
    except OSError as error:
        raise SyncError(f"GitHub CLI is unavailable: {error}") from error
    if result.returncode:
        raise SyncError(
            f"GitHub CLI failed: {result.stderr.decode(errors='replace').strip()}"
        )
    return result.stdout


async def _remote_repository(root: Path, remote: str) -> str:
    """Resolve the configured Git remote to a GitHub repository selector."""
    from urllib.parse import urlsplit

    url = (await _git(root, "remote", "get-url", "--push", remote)).decode().strip()
    if "://" in url:
        parsed = urlsplit(url)
        host, path = parsed.hostname or "", parsed.path
    elif ":" in url and not url.startswith("/"):
        host, path = url.split(":", 1)
        host = host.rsplit("@", 1)[-1]
    else:
        host, path = "", url
    parts = path.removesuffix(".git").strip("/").split("/")
    if len(parts) < 2 or not all(parts[-2:]):
        raise SyncError("Configured remote does not identify a repository")
    name = "/".join(parts[-2:])
    return f"{host}/{name}" if host and host != "github.com" else name


async def _record_pr(
    root: Path, config: DeliveryConfig, branch: str, pr: str, repo: str
) -> None:
    path = anyio.Path(root) / ".specle" / "sync.json"
    await path.parent.mkdir(parents=True, exist_ok=True)
    ignore = path.parent / ".gitignore"
    try:
        contents = await ignore.read_text()
    except FileNotFoundError:
        contents = ""
    if (
        "/sync.json" not in contents.splitlines()
        and "/*.json" not in contents.splitlines()
    ):
        await ignore.write_text(
            contents
            + ("\n" if contents and not contents.endswith("\n") else "")
            + "/sync.json\n"
        )
    await path.write_text(
        json.dumps(
            {
                "branch": branch,
                "pr": pr,
                "remote": config.remote,
                "target_branch": config.target_branch,
                "repository": repo,
            },
            indent=2,
        )
        + "\n"
    )


async def check_delivery(root: Path) -> str:
    """Check and finalise the most recent PR delivery."""
    notice = await _require_idle(root, cleanup=True)
    path = anyio.Path(root) / ".specle" / "sync.json"
    try:
        record = json.loads(await path.read_text())
        pr, repo, remote, target = (
            record[k] for k in ("pr", "repository", "remote", "target_branch")
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SyncError("No usable sync PR record found") from error
    raw = await _github(
        root, "pr", "view", pr, "--repo", repo, "--json", "state", "--jq", ".state"
    )
    state = raw.decode().strip().upper()
    if state == "CLOSED":
        await path.unlink()
        return _report(notice, f"Sync PR {pr} closed without merging.")
    if state != "MERGED":
        return _report(notice, f"Sync PR {pr}: {state.lower() or 'unknown'}.")
    if await _remote_repository(root, remote) != repo:
        raise SyncError(
            "Configured push destination no longer matches the sync PR repository"
        )
    push_url = (
        (await _git(root, "remote", "get-url", "--push", remote)).decode().strip()
    )
    await _finalise_pr(root, push_url, target)
    await path.unlink()
    return _report(notice, f"Sync PR {pr} merged; updated {target}.")


async def _finalise_pr(root: Path, push_url: str, target: str) -> None:
    """Return to the target and fast-forward while retaining existing work."""
    await _merge_with_work_preserved(root, target, "FETCH_HEAD", fetch_url=push_url)


async def _merge_local_branch(root: Path, target: str, branch: str) -> None:
    await _merge_with_work_preserved(root, target, branch)


async def _merge_with_work_preserved(
    root: Path, target: str, ref: str, *, fetch_url: str | None = None
) -> None:
    before = await _git(root, "rev-parse", "-q", "--verify", "refs/stash", check=False)
    await _git(
        root, "stash", "push", "--include-untracked", "-m", "specle sync finalisation"
    )
    after = await _git(root, "rev-parse", "-q", "--verify", "refs/stash", check=False)
    stashed = bool(after and after != before)
    try:
        await _git(root, "switch", target)
        if fetch_url is not None:
            await _git(root, "fetch", fetch_url, target)
        await _git(root, "merge", "--ff-only", ref)
    except SyncError as error:
        if stashed:
            raise SyncError(
                f"{error}; work is retained in git stash for recovery"
            ) from error
        raise
    if stashed:
        try:
            await _git(root, "stash", "pop", "--index")
        except SyncError as error:
            raise SyncError(
                f"{error}; work remains in git stash for recovery"
            ) from error


async def resume_delivery(root: Path, config: DeliveryConfig, branch: str) -> str:
    """Retry delivery of a previously committed inventory branch."""
    notice = await _require_idle(root, cleanup=True)
    shared_target = config.model == "upstream-shared" and branch == config.target_branch
    expected_prefix = f"{config.branch_prefix}/specle-sync-"
    if not shared_target and (
        not branch.startswith(expected_prefix)
        or not branch[len(expected_prefix) :].isalnum()
    ):
        raise SyncError("Not a recognised spec inventory branch")
    ref = f"refs/heads/{branch}"
    await _git(root, "rev-parse", "--verify", ref)
    subject = (await _git(root, "show", "-s", "--format=%s", ref)).decode().strip()
    if subject != "chore: synchronise spec inventory":
        raise SyncError("Branch does not contain a recognised inventory commit")
    paths = (
        (
            await _git(
                root, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", ref
            )
        )
        .decode()
        .splitlines()
    )
    if not paths or any(
        not p.startswith((".specle/specs/", ".specle/archive/")) for p in paths
    ):
        raise SyncError("Inventory commit contains unexpected paths")
    current = (await _git(root, "branch", "--show-current")).decode().strip()
    if config.model == "upstream-shared":
        if current != branch:
            raise SyncError("Switch to the configured target branch to resume")
        assert config.remote
        await _git(root, "push", config.remote, f"HEAD:{config.target_branch}")
        return _report(
            notice, f"Pushed spec inventory to {config.remote}/{config.target_branch}."
        )
    if config.model == "local-branch":
        if current == branch:
            await _git(root, "switch", config.target_branch)
            current = config.target_branch
        if current != config.target_branch:
            raise SyncError(
                "Switch to the recorded sync branch or configured target to resume"
            )
        await _git(root, "merge", "--ff-only", branch)
        if config.push_after_merge:
            assert config.remote
            await _git(root, "push", config.remote, config.target_branch)
        return _report(notice, f"Merged spec inventory into {config.target_branch}.")
    if config.model != "upstream-branch" or current != branch:
        raise SyncError(
            "The selected branch and delivery model cannot be resumed this way"
        )
    assert config.remote
    await _git(root, "push", "-u", config.remote, branch)
    repo = await _remote_repository(root, config.remote)
    try:
        pr = (
            (
                await _github(
                    root,
                    "pr",
                    "view",
                    branch,
                    "--repo",
                    repo,
                    "--json",
                    "url",
                    "--jq",
                    ".url",
                )
            )
            .decode()
            .strip()
        )
    except SyncError as error:
        if "no pull requests found" not in str(error).lower():
            raise
        pr = (
            (
                await _github(
                    root,
                    "pr",
                    "create",
                    "--repo",
                    repo,
                    "--base",
                    config.target_branch,
                    "--head",
                    branch,
                    "--title",
                    "chore: synchronise spec inventory",
                    "--body",
                    "## Summary\n\nSynchronise pending Specle inventory records.\n\n## Changes\n\nDeliver the selected spec and archive records.\n\n## Impact\n\nUpdate the shared spec inventory.",
                )
            )
            .decode()
            .strip()
        )
    await _record_pr(root, config, branch, pr, repo)
    return _report(notice, await _request_auto_merge(root, config, pr))


async def _request_auto_merge(root: Path, config: DeliveryConfig, pr: str) -> str:
    """Request auto-merge when available, preserving the PR on failure."""
    try:
        await _github(root, "pr", "merge", pr, "--auto", f"--{config.merge_method}")
    except SyncError as error:
        return f"Spec inventory PR: {pr}; auto-merge could not be requested: {error}"
    return f"Spec inventory PR: {pr}; auto-merge requested."


async def describe_availability(root: Path) -> str | None:
    """Report why a real sync is blocked without preventing a dry run."""
    try:
        await _require_idle(root)
    except SyncError as error:
        return str(error)
    return None
