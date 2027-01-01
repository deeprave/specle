"""Shared per-change registry for independent session associations."""

import json
from contextlib import AsyncExitStack
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name
from specle.collection_locks import collection_lock
from specle.file_writing import replace_text
from specle.paths import SpeclePaths, ensure_control_ignores, project_name
from specle.project_registry import (
    ProjectRegistryError,
    _lookup_in_projects,
    _read,
    _saved_status,
    lookup_project,
)


class SessionRegistryError(ValueError):
    """The shared session registry cannot be safely accessed."""


async def _root(workspace: Path, *, require_control: bool = True) -> anyio.Path:
    return anyio.Path(
        (await SpeclePaths.resolve(workspace, require_control=require_control)).root
    )


async def _read_json(path: anyio.Path) -> object:
    try:
        return json.loads(await path.read_text())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SessionRegistryError(f"cannot read session registry: {error}") from error


async def _read_records(directory: anyio.Path) -> list[dict[str, str]]:
    entries = []
    async for path in directory.glob("*.json"):
        entry = await _read_json(path)
        if not isinstance(entry, dict) or entry.get("spec") != path.stem:
            raise SessionRegistryError(f"invalid session registry entry: {path}")
        entries.append(
            {
                key: value
                for key, value in entry.items()
                if key not in {"client", "state"}
            }
        )
    return sorted(entries, key=lambda item: item["spec"])


async def _open_registry(workspace: Path) -> tuple[anyio.Path, anyio.Path]:
    root = await _root(workspace)
    if not await root.is_dir():
        raise SessionRegistryError("Specle control directory is unavailable")
    await ensure_control_ignores(Path(root))
    directory = root / "sessions"
    await directory.mkdir(exist_ok=True)
    ignore = directory / ".gitignore"
    try:
        async with await anyio.open_file(ignore, "x") as file:
            await file.write("*\n")
    except FileExistsError:
        pass
    return root, directory


async def _project_owned(workspace: Path, root: anyio.Path) -> bool:
    if await (root / ".agents" / ".specle-shared-guidance").is_file():
        return False
    if await root.resolve() == await (anyio.Path(workspace) / ".specle").resolve():
        return True
    try:
        result = await anyio.run_process(
            ["git", "-C", str(workspace), "worktree", "list", "--porcelain", "-z"],
            check=False,
        )
    except FileNotFoundError:
        return False
    first = result.stdout.split(b"\0", 1)[0]
    if result.returncode or not first.startswith(b"worktree "):
        return False
    main = anyio.Path(first.removeprefix(b"worktree ").decode())
    return await root.resolve() == await (main / ".specle").resolve()


async def list_sessions(workspace: Path) -> list[dict[str, str]]:
    """List associations without changing the registry."""
    root = await _root(workspace, require_control=False)
    directory = root / "sessions"
    if not await directory.is_dir():
        return []
    async with AsyncFileLock(
        str(directory / ".lock"), run_in_executor=False, preserve_lock_file=True
    ):
        records = await _read_records(directory)
    projects = {
        project
        for entry in records
        if isinstance((project := entry.get("project")), str) and project.strip()
    }
    if (
        any(not entry.get("project") for entry in records)
        and len(projects) <= 1
        and await _project_owned(workspace, root)
    ):
        project = await lookup_project(Path(root), workspace) or await project_name(
            workspace
        )
        return [
            {**entry, "project": entry.get("project") or project} for entry in records
        ]
    return records


async def register_session(workspace: Path, entry: dict[str, str]) -> None:
    """Add or refresh a session under the shared registry lock."""
    if not is_change_name(entry.get("spec", "")) or any(
        not entry.get(key) for key in ("branch", "worktree")
    ):
        raise SessionRegistryError("invalid session association")
    if not Path(entry["worktree"]).is_absolute():
        raise SessionRegistryError("session worktree path must be absolute")
    for field in ("session_id", "host_id"):
        if field in entry and (
            not isinstance(entry[field], str) or not entry[field].strip()
        ):
            raise SessionRegistryError(f"invalid session identity: {field}")
    if "project" not in entry:
        worktree = Path(entry["worktree"])
        if not await anyio.Path(worktree).is_dir():
            raise SessionRegistryError(
                "session worktree is unavailable; specify project"
            )
        try:
            registered = await lookup_project(Path(await _root(workspace)), worktree)
        except (ProjectRegistryError, OSError) as error:
            raise SessionRegistryError(
                f"cannot resolve session project: {error}"
            ) from error
        entry = {"project": registered or await project_name(worktree), **entry}
    if not isinstance(entry["project"], str) or not entry["project"].strip():
        raise SessionRegistryError("invalid session project")
    control = await _root(workspace)
    async with AsyncExitStack() as stack:
        shared = not await _project_owned(workspace, control)
        if shared:
            await _check_session_caller(workspace, control, entry)
            try:
                with anyio.fail_after(30):
                    for collection in ("archive", "changes"):
                        folder = control / collection
                        await folder.mkdir(parents=True, exist_ok=True)
                        await stack.enter_async_context(
                            collection_lock(Path(folder / ".lock"), exclusive=False)
                        )
                    await stack.enter_async_context(
                        AsyncFileLock(
                            str(control / "changes" / f"{entry['spec']}.lock"),
                            run_in_executor=False,
                            preserve_lock_file=True,
                            fallback_to_soft=False,
                        )
                    )
            except TimeoutError as error:
                raise SessionRegistryError(
                    "timed out checking change ownership"
                ) from error
            await _check_session_change_owner(workspace, control, entry)
            await _check_session_caller(workspace, control, entry)
        await _write_session(workspace, entry, shared=shared)


async def _check_session_caller(
    workspace: Path,
    control: anyio.Path,
    entry: dict[str, str],
    *,
    projects: dict[str, list[str]] | None = None,
) -> None:
    try:
        caller = (
            await lookup_project(Path(control), workspace)
            if projects is None
            else await _lookup_in_projects(projects, workspace)
        )
        if caller is None:
            raise SessionRegistryError(
                "current project is not registered; use init or migrate with --shared"
            )
        worktree_project = (
            await lookup_project(Path(control), Path(entry["worktree"]))
            if projects is None
            else await _lookup_in_projects(projects, Path(entry["worktree"]))
        )
        if worktree_project != caller:
            raise SessionRegistryError(
                "session worktree does not belong to the current project"
            )
    except (ProjectRegistryError, OSError) as error:
        raise SessionRegistryError(
            f"cannot resolve current project: {error}"
        ) from error
    if caller != entry["project"]:
        raise SessionRegistryError(
            f"session belongs to project {entry['project']}, not current project {caller}"
        )


async def _check_session_change_owner(
    workspace: Path, control: anyio.Path, entry: dict[str, str]
) -> None:
    """Validate a shared change while its collection and change locks are held."""
    candidates = [
        control / collection / entry["spec"] for collection in ("changes", "archive")
    ]
    found = [path for path in candidates if await path.is_dir()]
    if len(found) > 1:
        raise SessionRegistryError("change ownership is ambiguous")
    if found:
        try:
            status = json.loads(await (found[0] / "status.json").read_text())
        except FileNotFoundError:
            try:
                status = await _saved_status(workspace, Path(found[0]))
            except ProjectRegistryError as error:
                raise SessionRegistryError(
                    "change project ownership is unresolved"
                ) from error
        except (OSError, UnicodeError, ValueError) as error:
            raise SessionRegistryError(
                "change project ownership is unresolved"
            ) from error
        if (
            not isinstance(status, dict)
            or not isinstance(status.get("project"), str)
            or not status["project"].strip()
        ):
            raise SessionRegistryError("change project ownership is unresolved")
        if status["project"] != entry["project"]:
            raise SessionRegistryError(
                f"change belongs to project {status['project']}, not {entry['project']}"
            )
        marker_file = found[0] / ".paused.json"
        if await marker_file.exists():
            try:
                marker = json.loads(await marker_file.read_text())
                if not isinstance(marker, dict):
                    raise TypeError("invalid pause marker")
                saved = marker.get("saved_status")
                if not isinstance(saved, dict) and isinstance(
                    marker.get("stash_ref"), str
                ):
                    saved = await _saved_status(workspace, Path(found[0]))
                if saved is not None:
                    if (
                        not isinstance(saved, dict)
                        or not isinstance(saved.get("project"), str)
                        or not saved["project"].strip()
                    ):
                        raise SessionRegistryError(
                            "saved change project ownership is unresolved"
                        )
                    if saved["project"] != entry["project"]:
                        raise SessionRegistryError(
                            f"change belongs to project {saved['project']}, not {entry['project']}"
                        )
            except (
                OSError,
                UnicodeError,
                json.JSONDecodeError,
                TypeError,
                ProjectRegistryError,
            ) as error:
                raise SessionRegistryError(
                    "saved change project ownership is unresolved"
                ) from error


async def _write_session(
    workspace: Path, entry: dict[str, str], *, shared: bool
) -> None:
    root, directory = await _open_registry(workspace)
    async with AsyncFileLock(
        str(directory / ".lock"), run_in_executor=False, preserve_lock_file=True
    ):
        for old in await _read_records(directory):
            if (
                old["spec"] == entry["spec"]
                and old.get("worktree") != entry["worktree"]
            ):
                raise SessionRegistryError(
                    "change already registered to another worktree"
                )
            if old.get("worktree") == entry["worktree"]:
                if any(old.get(key) != entry[key] for key in ("spec", "branch")) or (
                    old.get("project") and old["project"] != entry["project"]
                ):
                    raise SessionRegistryError(
                        "worktree already registered to another session"
                    )
                if (
                    old.get("session_id")
                    and "session_id" in entry
                    and entry["session_id"] != old["session_id"]
                ):
                    raise SessionRegistryError("conflicting session identity")
                entry = {**old, **entry}
        entry = {
            key: value for key, value in entry.items() if key not in {"client", "state"}
        }
        entry.setdefault("session_id", uuid4().hex)
        entry = {**entry, "revision": uuid4().hex}

        try:
            if shared:
                async with AsyncFileLock(
                    str(root / ".projects.lock"),
                    run_in_executor=False,
                    preserve_lock_file=True,
                ):
                    await _check_session_caller(
                        workspace, root, entry, projects=await _read(root)
                    )
                    await replace_text(
                        directory / f"{entry['spec']}.json",
                        json.dumps(entry, indent=2) + "\n",
                    )
            else:
                await replace_text(
                    directory / f"{entry['spec']}.json",
                    json.dumps(entry, indent=2) + "\n",
                )
        except (ProjectRegistryError, OSError) as error:
            raise SessionRegistryError(
                f"session registration incomplete; retry: {error}"
            ) from error


async def remove_session_checked(
    workspace: Path, worktree: str, revision: str, *, close_worktree: bool = False
) -> None:
    """Validate a Git worktree, optionally remove it, then remove its association."""
    if not Path(worktree).is_absolute():
        raise SessionRegistryError("session worktree path must be absolute")
    try:
        result = await anyio.run_process(
            ["git", "-C", str(workspace), "worktree", "list", "--porcelain", "-z"],
            check=False,
        )
        target = await anyio.Path(worktree).resolve()
        worktrees = {
            str(await anyio.Path(field[9:].decode()).resolve())
            for field in result.stdout.split(b"\0")
            if field.startswith(b"worktree ")
        }
    except (OSError, UnicodeError) as error:
        raise SessionRegistryError(f"cannot inspect Git worktrees: {error}") from error
    if result.returncode or str(target) not in worktrees or not await target.is_dir():
        raise SessionRegistryError(
            "session worktree is not present in the current Git repository"
        )
    records = await list_sessions(workspace)
    current = next((item for item in records if item.get("worktree") == worktree), None)
    if current is None:
        raise SessionRegistryError("session association not found")
    if not revision or current.get("revision") != revision:
        raise SessionRegistryError(
            "session association changed; cleanup did not remove it"
        )
    if close_worktree:
        result = await anyio.run_process(
            ["git", "-C", str(workspace), "worktree", "remove", worktree], check=False
        )
        if result.returncode:
            raise SessionRegistryError(
                "Git worktree removal failed: "
                + result.stderr.decode(errors="replace").strip()
            )
    await remove_session(workspace, worktree, revision)


async def remove_session(workspace: Path, worktree: str, revision: str) -> None:
    """Remove an inspected association if its revision is unchanged."""
    _, directory = await _open_registry(workspace)
    async with AsyncFileLock(
        str(directory / ".lock"), run_in_executor=False, preserve_lock_file=True
    ):
        current = next(
            (
                entry
                for entry in await _read_records(directory)
                if entry.get("worktree") == worktree
            ),
            None,
        )
        if current is None:
            raise SessionRegistryError("session association not found")
        if not revision or current.get("revision") != revision:
            raise SessionRegistryError(
                "session association changed; cleanup did not remove it"
            )
        await (directory / f"{current['spec']}.json").unlink()
