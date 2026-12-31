"""Shared per-change registry for independent session associations."""

import json
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name
from specle.file_writing import replace_text
from specle.paths import SpeclePaths, ensure_control_ignores, project_name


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
    if any(not entry.get("project") for entry in records):
        project = await project_name(workspace)
        return [{"project": project, **entry} for entry in records]
    return records


async def register_session(workspace: Path, entry: dict[str, str]) -> None:
    """Add or refresh a session under the shared registry lock."""
    if not is_change_name(entry.get("spec", "")) or any(
        not entry.get(key) for key in ("branch", "worktree")
    ):
        raise SessionRegistryError("invalid session association")
    if "project" not in entry:
        entry = {"project": await project_name(workspace), **entry}
    if not isinstance(entry["project"], str) or not entry["project"].strip():
        raise SessionRegistryError("invalid session project")
    if not Path(entry["worktree"]).is_absolute():
        raise SessionRegistryError("session worktree path must be absolute")
    _, directory = await _open_registry(workspace)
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
        await replace_text(
            directory / f"{entry['spec']}.json", json.dumps(entry, indent=2) + "\n"
        )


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
