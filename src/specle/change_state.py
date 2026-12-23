"""Durable Specle change records and local selection helpers."""

from __future__ import annotations

from pathlib import Path

import anyio

from specle.change_record import (
    ChangeIssue,
    ChangeRecord,
    ChangeStateError,
    ChangeStateSnapshot,
    is_change_name,
    read_change_state,
    resolve_change,
)
from specle.file_reading import read_regular_text
from specle.paths import SpeclePaths
from specle.state_enums import (
    SELECTED_CHANGE_KINDS,
    SIDECAR_KINDS,
    TERMINAL_STATUSES,
    ChangeKind,
)

__all__ = [
    "ChangeIssue",
    "ChangeRecord",
    "ChangeStateError",
    "ChangeStateSnapshot",
    "is_change_name",
    "read_active_sidecars",
    "read_active_sidecars_in_order",
    "read_change_state",
    "refresh_record",
    "resolve_change",
    "resolve_optional_spec",
]


async def read_active_sidecars(
    target_directory: Path, snapshot: ChangeStateSnapshot
) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """Read worktree-local sidecars without interpreting membership as delivery."""
    return await _read_active_sidecars(target_directory, snapshot, ordered=False)


async def read_active_sidecars_in_order(
    target_directory: Path, snapshot: ChangeStateSnapshot
) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """Read worktree-local sidecars in registry order for presentation."""
    return await _read_active_sidecars(target_directory, snapshot, ordered=True)


async def _read_active_sidecars(
    target_directory: Path, snapshot: ChangeStateSnapshot, *, ordered: bool
) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """Read and validate the sidecar registry without changing it."""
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
    if names:
        try:
            selected = await ChangeRecord.selected(target_directory)
        except ChangeStateError:
            selected = None
        selected_record = records.get(selected) if selected else None
        selected_status = (
            (await selected_record.status())[0] if selected_record else None
        )
        if selected_status and selected_status.get("kind") == ChangeKind.SPIKE:
            issues.append("active sidecars cannot coexist with a selected spike")
        elif len(names) > 1 and (
            not selected_status
            or selected_status.get("kind") not in SELECTED_CHANGE_KINDS
            or (
                selected_record is not None
                and (await selected_record.pause_marker()) != (None, None)
            )
        ):
            issues.append("multiple active sidecars require a selected change")
    return True, tuple(names if ordered else sorted(names)), tuple(issues)


async def resolve_optional_spec(
    target_directory: Path, name: str | None
) -> ChangeRecord:
    """Locate an explicit change or require the worktree's selected change."""
    resolved_name = name or await ChangeRecord.selected(target_directory)
    if resolved_name is None:
        raise ChangeStateError("no change selected; provide a change name")
    return await ChangeRecord.locate(
        target_directory, resolved_name, tolerant_archive_dates=True
    )


async def read_sidecar_registry(target_directory: Path) -> str:
    """Read the worktree-local sidecar registry as a regular text file."""
    return await read_regular_text(
        anyio.Path(SpeclePaths(target_directory).current_sidecars)
    )


async def refresh_record(record: ChangeRecord) -> ChangeRecord:
    """Reacquire a snapshot record and load its status after cache eviction."""
    refreshed = await record.reacquire()
    status, diagnostic = await refreshed.status()
    if status is None:
        raise ChangeStateError(diagnostic or "Unable to read change status")
    return refreshed
