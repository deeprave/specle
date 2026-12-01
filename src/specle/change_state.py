"""Durable Specle change records and local selection helpers."""

from __future__ import annotations

from pathlib import Path

import anyio

from specle.file_reading import read_regular_text
from specle.paths import SpeclePaths
from specle.spec_record import (
    ChangeIssue,
    ChangeStateError,
    ChangeStateSnapshot,
    SpecRecord,
    is_change_name,
    read_change_state,
    resolve_change,
)
from specle.state_enums import (
    SIDECAR_KINDS,
    TERMINAL_STATUSES,
)

__all__ = [
    "ChangeIssue",
    "ChangeStateError",
    "ChangeStateSnapshot",
    "SpecRecord",
    "is_change_name",
    "read_active_sidecars",
    "read_change_state",
    "refresh_record",
    "resolve_change",
]


async def read_active_sidecars(
    target_directory: Path, snapshot: ChangeStateSnapshot
) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """Read worktree-local sidecars without interpreting membership as delivery."""
    try:
        contents = await read_sidecar_registry(target_directory)
    except FileNotFoundError:
        return False, (), ()
    except (OSError, UnicodeDecodeError):
        return True, (), ("unreadable sidecar registry",)
    records = {record.name: record for record in snapshot.active}
    names: list[str] = []
    issues: list[str] = []
    seen: set[str] = set()
    for name in contents.splitlines():
        if not is_change_name(name):
            issues.append("invalid sidecar registry entry")
            continue
        if name in seen:
            issues.append("duplicate sidecar registry entry")
            continue
        seen.add(name)
        record = records.get(name)
        if record is not None:
            try:
                record = await refresh_record(record)
            except ChangeStateError as error:
                issues.append(str(error))
                continue
        if (
            record is None
            or ((await record.status())[0] or {}).get("kind") not in SIDECAR_KINDS
            or ((await record.status())[0] or {}).get("status") in TERMINAL_STATUSES
        ):
            issues.append(f"stale sidecar: {name}")
        else:
            names.append(name)
    return True, tuple(sorted(names)), tuple(issues)


async def read_sidecar_registry(target_directory: Path) -> str:
    """Read the worktree-local sidecar registry as a regular text file."""
    return await read_regular_text(
        anyio.Path(SpeclePaths(target_directory).current_sidecars)
    )


async def refresh_record(record: SpecRecord) -> SpecRecord:
    """Reacquire a snapshot record and load its status after cache eviction."""
    refreshed = await record.reacquire()
    status, diagnostic = await refreshed.status()
    if status is None:
        raise ChangeStateError(diagnostic or "Unable to read spec status")
    return refreshed
