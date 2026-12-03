"""Cross-worktree registry for known independent session associations."""

import json
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.file_writing import replace_text
from specle.spec_record import is_change_name


class SessionRegistryError(ValueError):
    """The shared session registry cannot be safely accessed."""


async def _registry_root(workspace: Path) -> anyio.Path:
    result = await anyio.run_process(
        [
            "git",
            "--no-optional-locks",
            "-C",
            str(workspace),
            "worktree",
            "list",
            "--porcelain",
            "-z",
        ],
        check=False,
    )
    if result.returncode != 0:
        raise SessionRegistryError("cannot inspect repository worktrees")
    first = result.stdout.split(b"\0\0", 1)[0].split(b"\0")
    if not first or not first[0].startswith(b"worktree ") or b"bare" in first:
        raise SessionRegistryError("main worktree is unavailable")
    root = anyio.Path(first[0][len(b"worktree ") :].decode()) / ".specle"
    if not await root.is_dir():
        raise SessionRegistryError("main worktree Specle directory is unavailable")
    return root


async def _read(path: anyio.Path) -> list[dict[str, str]]:
    try:
        data = json.loads(await path.read_text())
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SessionRegistryError(f"cannot read session registry: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("sessions"), list):
        raise SessionRegistryError("invalid session registry")
    entries = data["sessions"]
    if any(not isinstance(entry, dict) for entry in entries):
        raise SessionRegistryError("invalid session registry entry")
    return entries


async def list_sessions(workspace: Path) -> list[dict[str, str]]:
    """Read atomically published session associations without changing them."""
    return await _read((await _registry_root(workspace)) / "sessions.json")


async def _require_ignored(root: anyio.Path) -> None:
    for name in ("sessions.json", "sessions.lock", ".sessions.json.example.tmp"):
        result = await anyio.run_process(
            [
                "git",
                "--no-optional-locks",
                "-C",
                str(root.parent),
                "check-ignore",
                "-q",
                f".specle/{name}",
            ],
            check=False,
        )
        if result.returncode != 0:
            raise SessionRegistryError(
                f"session registry file must be ignored: .specle/{name}"
            )


async def register_session(workspace: Path, entry: dict[str, str]) -> None:
    """Add or refresh a worktree association under a cross-process lock."""
    if not is_change_name(entry.get("spec", "")) or any(
        not entry.get(key) for key in ("branch", "worktree", "client", "state")
    ):
        raise SessionRegistryError("invalid session association")
    if not Path(entry["worktree"]).is_absolute():
        raise SessionRegistryError("session worktree path must be absolute")
    if entry["state"] not in {"pending", "ready"}:
        raise SessionRegistryError("session state must be pending or ready")
    root = await _registry_root(workspace)
    await _require_ignored(root)
    path = root / "sessions.json"
    async with AsyncFileLock(
        str(root / "sessions.lock"), run_in_executor=False, preserve_lock_file=True
    ):
        entries = await _read(path)
        for item in entries:
            if item.get("worktree") == entry["worktree"] and any(
                item.get(key) != entry[key] for key in ("spec", "branch", "client")
            ):
                raise SessionRegistryError(
                    "worktree already registered to another session"
                )
            if item.get("worktree") == entry["worktree"]:
                if (
                    item.get("session_id")
                    and entry.get("session_id")
                    and item["session_id"] != entry["session_id"]
                ):
                    raise SessionRegistryError(
                        "worktree already registered to another session"
                    )
                entry = {**item, **entry}
        entries = [
            item for item in entries if item.get("worktree") != entry["worktree"]
        ]
        entries.append({**entry, "revision": uuid4().hex})
        await replace_text(path, json.dumps({"sessions": entries}, indent=2) + "\n")


async def remove_session(workspace: Path, worktree: str, revision: str) -> None:
    """Remove one worktree association after the caller completes cleanup."""
    root = await _registry_root(workspace)
    await _require_ignored(root)
    path = root / "sessions.json"
    async with AsyncFileLock(
        str(root / "sessions.lock"), run_in_executor=False, preserve_lock_file=True
    ):
        entries = await _read(path)
        current = next(
            (item for item in entries if item.get("worktree") == worktree), None
        )
        if current is None:
            raise SessionRegistryError("session association not found")
        if not revision or current.get("revision") != revision:
            raise SessionRegistryError(
                "session association changed; cleanup did not remove it"
            )
        remaining = [entry for entry in entries if entry.get("worktree") != worktree]
        await replace_text(path, json.dumps({"sessions": remaining}, indent=2) + "\n")
