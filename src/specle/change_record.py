"""Lazy change records and their process-local freshness-aware cache."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from collections import OrderedDict
from dataclasses import dataclass
from enum import StrEnum, auto
from pathlib import Path
from typing import TYPE_CHECKING

import anyio

from specle.file_reading import read_regular_text
from specle.paths import ArtifactName, SpeclePaths
from specle.schema_registry import (
    SCHEMA_IDENTIFIERS,
    SchemaRegistryError,
    validate_instance,
)
from specle.state_enums import (
    SELECTED_CHANGE_KINDS,
    SIDECAR_KINDS,
    ChangeKind,
    ChangeStatus,
    ReviewReadiness,
)

if TYPE_CHECKING:
    from specle.lifecycle import Lifecycle

_WINDOWS_RESERVED_NAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{number}" for number in range(1, 10)),
    *(f"lpt{number}" for number in range(1, 10)),
}


@dataclass(frozen=True, slots=True)
class ChangeIssue:
    """One discoverable change directory whose durable state cannot be read."""

    name: str
    directory: Path
    archived: bool
    diagnostic: str
    kind: str | None = None


def is_change_name(value: str) -> bool:
    """Return whether value is a safe Unicode name with ASCII dash separators."""
    if value in {"", ".", ".."} or "\x00" in value:
        return False
    if value != value.lower():
        return False
    if not all(c.isalpha() or c.isdigit() for c in (value[0], value[-1])):
        return False
    if os.sep in value or (os.altsep is not None and os.altsep in value):
        return False
    if unicodedata.normalize("NFC", value) != value:
        return False
    if value.casefold() in _WINDOWS_RESERVED_NAMES:
        return False
    return all(
        part
        and all(
            character.isalnum() or unicodedata.category(character).startswith("M")
            for character in part
        )
        for part in value.split("-")
    )


_CAPACITY = 128
_TTL = 60.0
MISSING_PAUSE_REF = (
    "SAVED WORK LOST: the recorded protected ref is missing; resume is "
    "unrecoverable. Activate the change as a brand new change."
)


class StaleChangeRecord(RuntimeError):
    """A discarded record must be obtained again from its cache."""


class ArtifactState(StrEnum):
    AVAILABLE = auto()
    EMPTY = auto()
    MISSING = auto()
    UNREADABLE = auto()
    MALFORMED = auto()


@dataclass(frozen=True, slots=True)
class Artifact:
    """An artifact's explicit read outcome."""

    state: ArtifactState
    content: str | None = None
    diagnostic: str | None = None


async def _mtime(path: anyio.Path) -> int | None:
    try:
        return (await path.stat()).st_mtime_ns
    except FileNotFoundError:
        return None


class ChangeRecord:
    """A change identity whose file contents are loaded on demand."""

    def __init__(
        self,
        name: str,
        directory: Path,
        archived: bool,
        *,
        tolerant_archive_dates: bool = False,
        root: Path,
    ) -> None:
        self.root = root
        self.name = name
        self.directory = directory
        self.archived = archived
        self.tolerant_archive_dates = tolerant_archive_dates
        self._artifacts: dict[str, Artifact] = {}
        self._mtimes: dict[str, int | None] = {}
        self._status: dict[str, object] | None = None
        self._stale = False
        self._directory_identity: tuple[int, int] | None = None
        self._lock = anyio.Lock()
        self._created = anyio.current_time()

    @classmethod
    async def for_directory(cls, root: Path, directory: Path) -> ChangeRecord:
        """Open a discovered change directory, including one with an invalid name."""
        return cls(
            directory.name,
            directory,
            directory.parent == (await SpeclePaths.resolve(root)).archive,
            root=root,
        )

    @staticmethod
    async def parse_status_evidence(contents: bytes) -> dict[str, object] | None:
        """Read partial status JSON as evidence without imposing the status schema."""
        try:
            value = json.loads(contents)
        except ValueError:
            return None
        return value if isinstance(value, dict) else None

    async def artifacts(self) -> dict[str, bytes]:
        """Read the change's complete artifact inventory, including arbitrary files."""
        async with self._lock:
            self._ensure_current()
            directory = anyio.Path(self.directory)
            result: dict[str, bytes] = {}
            async for artifact in directory.rglob("*"):
                if await artifact.is_symlink():
                    raise OSError(f"cannot compare symbolic link: {artifact}")
                if await artifact.is_file():
                    result[
                        str(Path(artifact).relative_to(self.directory))
                    ] = await artifact.read_bytes()
            self._ensure_current()
            return result

    def _ensure_current(self) -> None:
        if self._stale:
            raise StaleChangeRecord(
                "Change record is stale; obtain it from the cache again"
            )

    async def artifact(self, name: ArtifactName) -> Artifact:
        async with self._lock:
            if (
                name
                in {
                    ArtifactName.STORY,
                    ArtifactName.REQUIREMENTS,
                    ArtifactName.ACCEPTANCE,
                }
                and not self.archived
            ):
                marker = await self._sidecar_pause_marker()
                if marker is not None:
                    field = {
                        ArtifactName.STORY: "restart_spec",
                        ArtifactName.REQUIREMENTS: "restart_requirements",
                        ArtifactName.ACCEPTANCE: "restart_acceptance",
                    }[name]
                    if isinstance(marker.get(field), str):
                        return Artifact(ArtifactState.AVAILABLE, str(marker[field]))
            return await self._artifact(ArtifactName(name))

    async def _artifact(self, name: ArtifactName) -> Artifact:
        self._ensure_current()
        if name not in self._artifacts:
            path = anyio.Path(self.directory) / name
            try:
                contents = await read_regular_text(path)
                result = Artifact(
                    ArtifactState.AVAILABLE
                    if contents.strip()
                    else ArtifactState.EMPTY,
                    contents,
                )
                self._mtimes[name] = await _mtime(path)
            except FileNotFoundError:
                result = Artifact(ArtifactState.MISSING)
                self._mtimes[name] = None
            except (OSError, UnicodeDecodeError) as error:
                result = Artifact(ArtifactState.UNREADABLE, diagnostic=str(error))
                self._mtimes.pop(name, None)
            self._ensure_current()
            if result.state == ArtifactState.AVAILABLE:
                self._artifacts[name] = result
            return result
        return self._artifacts[name]

    async def status(self) -> tuple[dict[str, object] | None, str | None]:
        async with self._lock:
            self._ensure_current()
            path = anyio.Path(self.directory) / ArtifactName.STATUS
            if not self.archived:
                saved_sidecar = await self._status_in_sidecar_marker(path)
                if saved_sidecar is not None:
                    return saved_sidecar, None
                missing_ref = await self._missing_pause_ref()
                if missing_ref is not None:
                    return None, missing_ref
                saved = await self._status_in_own_pause_ref(path)
                if saved is not None:
                    return saved, None
            if self._status is not None:
                return self._status, None
            artifact = await self._artifact(ArtifactName.STATUS)
            if artifact.state == ArtifactState.MISSING:
                return None, f"missing {path}"
            if artifact.state == ArtifactState.UNREADABLE:
                return None, f"{path}: unreadable JSON: {artifact.diagnostic}"
            assert artifact.content is not None
            status, diagnostic = await self._parse_status(
                path,
                tolerant_archive_dates=self.tolerant_archive_dates,
                contents=artifact.content,
            )
            self._ensure_current()
            if status is not None:
                self._status = status
            else:
                self._artifacts.pop(ArtifactName.STATUS, None)
            return status, diagnostic

    async def _missing_pause_ref(self) -> str | None:
        """Report a missing change-owned ref without replacing its marker."""
        artifact = await self._artifact(ArtifactName.PAUSED)
        if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
            return None
        try:
            marker = json.loads(artifact.content)
            if not isinstance(marker, dict):
                return None
            await validate_instance(marker)
        except (json.JSONDecodeError, SchemaRegistryError):
            return None
        ref = marker.get("stash_ref")
        if (
            marker.get("spec") != self.name
            or marker.get("change") is not None
            or not isinstance(ref, str)
        ):
            return None
        try:
            result = await anyio.run_process(
                [
                    "git",
                    "--no-optional-locks",
                    "-C",
                    str(marker.get("worktree") or self.root),
                    "rev-parse",
                    "--verify",
                    "--quiet",
                    "--end-of-options",
                    f"{ref}^{{commit}}",
                ],
                check=False,
            )
        except OSError:
            return f"Cannot verify protected ref: {ref}"
        if result.returncode == 1:
            return MISSING_PAUSE_REF
        if result.returncode != 0:
            return f"Cannot verify protected ref: {ref}"
        return None

    async def _status_in_sidecar_marker(
        self, path: anyio.Path
    ) -> dict[str, object] | None:
        """Read a paused sidecar's own saved status without its change's ref."""
        marker = await self._sidecar_pause_marker()
        if marker is None:
            return None
        try:
            status, _ = await self._parse_status(
                path,
                tolerant_archive_dates=self.tolerant_archive_dates,
                contents=json.dumps(marker["saved_status"]),
            )
        except TypeError:
            return None
        if status is None or status.get("kind") not in SIDECAR_KINDS:
            return None
        return status

    async def _sidecar_pause_marker(self) -> dict[str, object] | None:
        """Load sidecar-owned restart data while the record lock is held."""
        artifact = await self._artifact(ArtifactName.PAUSED)
        if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
            return None
        try:
            marker = json.loads(artifact.content)
            if not isinstance(marker, dict):
                return None
            await validate_instance(marker)
            saved = marker.get("saved_status")
            if (
                marker.get("spec") != self.name
                or not isinstance(marker.get("change"), str)
                or marker.get("stash_ref") is not None
                or not isinstance(marker.get("restart_spec"), str)
                or not isinstance(saved, dict)
            ):
                return None
        except (json.JSONDecodeError, SchemaRegistryError):
            return None
        return marker

    async def _status_in_own_pause_ref(
        self, path: anyio.Path
    ) -> dict[str, object] | None:
        """Read a paused change's saved status without restoring its work."""
        artifact = await self._artifact(ArtifactName.PAUSED)
        if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
            return None
        try:
            marker = json.loads(artifact.content)
            if not isinstance(marker, dict):
                return None
            await validate_instance(marker)
        except (json.JSONDecodeError, SchemaRegistryError):
            return None
        ref = marker.get("stash_ref")
        head = marker.get("head")
        if (
            marker.get("spec") != self.name
            or marker.get("change") is not None
            or not isinstance(head, str)
        ):
            return None
        saved_status = marker.get("saved_status")
        if isinstance(saved_status, dict):
            status, _ = await self._parse_status(
                path,
                tolerant_archive_dates=self.tolerant_archive_dates,
                contents=json.dumps(saved_status),
            )
            if status is not None and status.get("kind") in {
                *SELECTED_CHANGE_KINDS,
                *SIDECAR_KINDS,
            }:
                return status
        try:
            repo_root = Path(str(marker.get("worktree") or self.root))
            relative = Path(path).relative_to(repo_root).as_posix()
        except ValueError:
            return None
        pending = marker.get("pending_renames", [])
        if not isinstance(pending, list):
            return None
        for item in reversed(pending):
            if not isinstance(item, dict):
                return None
            old, new = item.get("old"), item.get("new")
            if not isinstance(old, str) or not isinstance(new, str):
                return None
            prefix = f".specle/changes/{new}/"
            if relative.startswith(prefix):
                relative = f".specle/changes/{old}/" + relative[len(prefix) :]
        trees = [head]
        if isinstance(ref, str) and ref.startswith("refs/"):
            trees = [f"{ref}^3", ref, head]
        for tree in trees:
            try:
                result = await anyio.run_process(
                    [
                        "git",
                        "--no-optional-locks",
                        "-C",
                        str(repo_root),
                        "show",
                        f"{tree}:{relative}",
                    ],
                    check=False,
                )
                if result.returncode != 0:
                    continue
                status, _ = await self._parse_status(
                    path,
                    tolerant_archive_dates=self.tolerant_archive_dates,
                    contents=result.stdout.decode("utf-8"),
                )
            except (OSError, UnicodeDecodeError):
                return None
            if status is not None and status.get("kind") in {
                *SELECTED_CHANGE_KINDS,
                *SIDECAR_KINDS,
            }:
                return status
        return None

    async def pause_marker(self) -> tuple[dict[str, object] | None, str | None]:
        """Read a pause record."""
        async with self._lock:
            name = ArtifactName.PAUSED
            artifact = await self._artifact(name)
            path = anyio.Path(self.directory) / name
            if artifact.state == ArtifactState.MISSING:
                return None, None
            if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
                return None, f"{path}: unreadable pause marker"
            try:
                marker = json.loads(artifact.content)
                if not isinstance(marker, dict):
                    raise SchemaRegistryError("pause marker must be an object")
                if marker.get("$schema") != SCHEMA_IDENTIFIERS["pause-marker"]:
                    raise SchemaRegistryError("unsupported pause-marker schema")
                await validate_instance(marker)
            except (json.JSONDecodeError, SchemaRegistryError) as error:
                return None, f"{path}: invalid pause marker: {error}"
            return marker, None

    @classmethod
    async def snapshot(
        cls, root: Path, *, tolerant_archive_dates: bool = False, listing: bool = False
    ) -> ChangeStateSnapshot:
        """Asynchronously read all discoverable state without changing the target."""
        target = await anyio.Path(root).expanduser()
        target = await target.resolve()
        diagnostics: list[str] = []
        active, active_issues = await cls.discover(
            Path(target), False, diagnostics, listing=listing
        )
        archived, archived_issues = await cls.discover(
            Path(target),
            True,
            diagnostics,
            tolerant_archive_dates=tolerant_archive_dates,
            listing=listing,
        )
        if not listing:
            _report_duplicate_names(
                [*active, *archived, *active_issues, *archived_issues], diagnostics
            )
        selected_name = await _read_current_change(
            anyio.Path(SpeclePaths(Path(target)).current_change),
            diagnostics,
            listing=listing,
        )
        if selected_name is not None and selected_name not in {
            record.name for record in (*active, *archived)
        }:
            diagnostics.append(
                f"{SpeclePaths(Path(target)).current_change}: selected change is not active: {selected_name}"
            )
        return ChangeStateSnapshot(
            tuple(active),
            tuple(archived),
            tuple(active_issues),
            tuple(archived_issues),
            selected_name,
            tuple(diagnostics),
        )

    @classmethod
    async def selected(cls, root: Path) -> str | None:
        """Read the selected change name without discovering the inventory."""
        diagnostics: list[str] = []
        name = await _read_current_change(
            anyio.Path(SpeclePaths(root).current_change), diagnostics
        )
        if diagnostics:
            raise ChangeStateError("invalid or unreadable selector")
        return name

    @classmethod
    async def locate(
        cls, root: Path, name: str, *, tolerant_archive_dates: bool = False
    ) -> ChangeRecord:
        """Locate a unique active or archived change by its stable identity."""
        if not is_change_name(name):
            raise ChangeStateError("invalid change name")
        paths = await SpeclePaths.resolve(root)
        matches = []
        for archived in (False, True):
            directory = anyio.Path(paths.collection(archived))
            if await directory.is_dir():
                matches.extend(
                    [
                        (entry.name, archived)
                        async for entry in directory.iterdir()
                        if is_change_name(entry.name.lower())
                        and entry.name.casefold() == name.casefold()
                        and await entry.is_dir()
                    ]
                )
        if len(matches) > 1:
            raise ChangeStateError(f"duplicate change name: {name!r}")
        if not matches:
            raise ChangeStateError(f"no active or archived change named {name!r}")
        actual_name, archived = matches[0]
        return await record_cache.get(
            root,
            actual_name,
            archived=archived,
            tolerant_archive_dates=tolerant_archive_dates,
        )

    @classmethod
    async def resolve(
        cls, snapshot: ChangeStateSnapshot, name: str, *, allow_archived: bool = False
    ) -> ChangeRecord:
        """Resolve a stable name to one record, never guessing on ambiguity."""
        all_matches = [
            record
            for record in (*snapshot.active, *snapshot.archived)
            if record.name.casefold() == name.casefold()
        ]
        issue_matches = [
            issue
            for issue in (*snapshot.active_issues, *snapshot.archived_issues)
            if issue.name.casefold() == name.casefold()
        ]
        if len(all_matches) + len(issue_matches) > 1:
            raise ChangeStateError(f"duplicate change name: {name!r}")
        matches = [
            record for record in all_matches if allow_archived or not record.archived
        ]
        if len(matches) != 1:
            location = "active or archived" if allow_archived else "active"
            raise ChangeStateError(f"no unique {location} change named {name!r}")
        record = matches[0]
        return await record.reacquire()

    @classmethod
    async def discover(
        cls,
        root: Path,
        archived: bool,
        diagnostics: list[str],
        *,
        tolerant_archive_dates: bool = False,
        listing: bool = False,
    ) -> tuple[list[ChangeRecord], list[ChangeIssue]]:
        collection = anyio.Path((await SpeclePaths.resolve(root)).collection(archived))
        if not await collection.exists():
            return [], []
        if not await collection.is_dir():
            diagnostics.append(f"{collection}: expected a directory")
            return [], []
        records: list[ChangeRecord] = []
        issues: list[ChangeIssue] = []
        directories = [
            path
            async for path in collection.iterdir()
            if not path.name.startswith(".") and await path.is_dir()
        ]
        for directory in sorted(directories, key=lambda path: path.name):
            path = Path(directory)
            if not listing and not is_change_name(directory.name):
                diagnostic = f"{directory}: invalid change directory name"
                diagnostics.append(diagnostic)
                issues.append(ChangeIssue(directory.name, path, archived, diagnostic))
                continue
            record = (
                cls(
                    directory.name,
                    path,
                    archived,
                    root=root,
                    tolerant_archive_dates=tolerant_archive_dates,
                )
                if listing
                else await record_cache.get(
                    root,
                    directory.name,
                    archived=archived,
                    tolerant_archive_dates=tolerant_archive_dates,
                )
            )
            status, diagnostic = await record.status()
            if status is not None:
                records.append(record)
            else:
                assert diagnostic is not None
                diagnostics.append(diagnostic)
                kind = None
                if diagnostic == MISSING_PAUSE_REF and not archived:
                    marker, marker_diagnostic = await record.pause_marker()
                    saved = (marker or {}).get("saved_status")
                    if marker_diagnostic is None and isinstance(saved, dict):
                        saved_status, _ = await cls._parse_status(
                            directory / ArtifactName.STATUS,
                            tolerant_archive_dates=tolerant_archive_dates,
                            contents=json.dumps(saved),
                        )
                        if (
                            saved_status is not None
                            and marker is not None
                            and marker.get("spec") == directory.name
                            and marker.get("lifecycle_status")
                            == saved_status.get("status")
                        ):
                            value = saved_status.get("kind")
                            if isinstance(value, str):
                                kind = value
                issues.append(
                    ChangeIssue(directory.name, path, archived, diagnostic, kind)
                )
        return records, issues

    @staticmethod
    async def _parse_status(
        path: anyio.Path,
        *,
        tolerant_archive_dates: bool = False,
        contents: str,
    ) -> tuple[dict[str, object] | None, str | None]:
        try:
            value = json.loads(contents)
        except json.JSONDecodeError as error:
            return None, f"{path}: malformed JSON: {error.msg}"
        except ValueError:
            return None, f"{path}: malformed JSON: invalid numeric value"
        if not isinstance(value, dict):
            return None, f"{path}: expected a JSON object"
        dependencies = value.get("dependencies")
        if isinstance(dependencies, list) and any(
            not isinstance(name, str) or not is_change_name(name)
            for name in dependencies
        ):
            return None, f"{path}: invalid dependencies"
        try:
            if value.get("$schema") not in {
                SCHEMA_IDENTIFIERS["change-status"],
            }:
                raise SchemaRegistryError("unsupported change-status schema")
            checked = value
            if tolerant_archive_dates:
                checked = {
                    key: item
                    for key, item in value.items()
                    if key not in {"archived_at", "cancelled_at"}
                }
            kind = value.get("kind")
            status = value.get("status")
            if isinstance(kind, str) and ChangeKind.from_string(kind) is None:
                raise SchemaRegistryError("unsupported kind")
            if isinstance(status, str) and ChangeStatus.from_string(status) is None:
                raise SchemaRegistryError("unsupported status")
            await validate_instance(checked)
            assert isinstance(kind, str) and isinstance(status, str)
            value["kind"] = ChangeKind.from_string(kind)
            value["status"] = ChangeStatus.from_string(status)
        except SchemaRegistryError as error:
            return None, f"{path}: invalid contract: {error}"
        return value, None

    async def _refresh(self) -> None:
        """Invalidate only artifacts whose observed modification time changed."""
        async with self._lock:
            self._ensure_current()
            for filename, stamp in tuple(self._mtimes.items()):
                try:
                    current = await _mtime(anyio.Path(self.directory) / filename)
                except OSError:
                    continue
                if current != stamp:
                    self._artifacts.pop(filename, None)
                    self._mtimes.pop(filename, None)
                    if filename == ArtifactName.STATUS:
                        self._status = None
            self._ensure_current()

    async def reacquire(self) -> ChangeRecord:
        return await record_cache.get(
            self.root,
            self.name,
            archived=self.archived,
            tolerant_archive_dates=self.tolerant_archive_dates,
        )

    async def review_readiness(self) -> ReviewReadiness:
        """Assess pending review actions and their recorded follow-up."""
        executed: list[str] = []
        pending = False
        blocked = False
        async with self._lock:
            artifact = await self._artifact(ArtifactName.REVIEW_FINDINGS)
            if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
                return ReviewReadiness.NONE
            try:
                data = json.loads(artifact.content)
            except json.JSONDecodeError:
                self._artifacts.pop(ArtifactName.REVIEW_FINDINGS, None)
                return ReviewReadiness.NONE
            if not isinstance(data, dict) or not isinstance(data.get("items"), list):
                self._artifacts.pop(ArtifactName.REVIEW_FINDINGS, None)
                return ReviewReadiness.NONE
            for item in data["items"]:
                if not isinstance(item, dict):
                    continue
                actions = item.get("review_actions")
                if isinstance(actions, dict) and any(
                    value in ("pending", "user-decision-pending")
                    for value in actions.values()
                ):
                    pending = True
                if item.get("decision") not in ("accept", "vary"):
                    continue
                dispatch = item.get("dispatch")
                if not isinstance(dispatch, dict) or dispatch.get("state") not in (
                    "complete",
                    "completed",
                ):
                    if item.get("route") == "define":
                        pass
                    else:
                        blocked = True
                    continue
                if dispatch.get("execution") == "execute":
                    name = dispatch.get("resulting_spec")
                    if not isinstance(name, str) or not name or name == self.name:
                        blocked = True
                        continue
                    executed.append(name)
        if not pending and not blocked and not executed:
            return ReviewReadiness.NONE
        parent, _ = await self.status()
        delivery = parent.get("delivery") if parent else None
        for name in executed:
            try:
                follow_up = await self.locate(self.root, name)
                status, _ = await follow_up.status()
            except (ChangeStateError, OSError):
                blocked = True
                continue
            if status and status.get("status") == ChangeStatus.COMPLETE:
                continue
            other_delivery = status.get("delivery") if status else None
            keys = (
                ("reference", "head_branch", "target_branch", "commit")
                if isinstance(delivery, dict) and delivery.get("reference")
                else ("branch", "commit")
                if isinstance(delivery, dict) and delivery.get("branch")
                else ("commit",)
            )
            parent_links = parent.get("relationships", []) if parent else []
            sidecar_links = status.get("relationships", []) if status else []
            sidecar_kind = status.get("kind") if status else None
            linked = (
                isinstance(parent_links, list)
                and isinstance(sidecar_links, list)
                and sum(
                    isinstance(link, dict)
                    and link.get("change") == name
                    and link.get("type") == sidecar_kind
                    and link.get("delivery") == "with-related-change"
                    for link in parent_links
                )
                == 1
                and sum(
                    isinstance(link, dict)
                    and link.get("change") == self.name
                    and link.get("type") == "origin"
                    and link.get("delivery") == "with-related-change"
                    for link in sidecar_links
                )
                == 1
                and sidecar_kind in (ChangeKind.BUGFIX, ChangeKind.REFACTOR)
            )
            jointly_committed = (
                status is not None
                and status.get("status") == ChangeStatus.COMMITTED
                and linked
                and isinstance(delivery, dict)
                and isinstance(other_delivery, dict)
                and all(
                    delivery.get(key) and delivery.get(key) == other_delivery.get(key)
                    for key in keys
                )
            )
            if not jointly_committed:
                blocked = True
        if blocked:
            return ReviewReadiness.BLOCKED
        return ReviewReadiness.READY if pending else ReviewReadiness.NONE

    async def task_plan(self) -> tuple[Artifact, int | None]:
        """Return the task artifact and count of unfinished tasks when valid."""
        async with self._lock:
            artifact = await self._artifact(ArtifactName.TASKS)
            if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
                return artifact, None
            lines: list[str] = []
            fence: str | None = None
            for line in artifact.content.splitlines():
                marker = re.match(r"^\s*(`{3,}|~{3,})", line)
                if marker:
                    value = marker.group(1)
                    if fence is None:
                        fence = value
                    elif value[0] == fence[0] and len(value) >= len(fence):
                        fence = None
                    continue
                if fence is None and re.match(r"^\s*[-*+]\s+\[", line):
                    lines.append(line)
            if fence is not None or any(
                not re.match(r"^\s*[-*+]\s+\[[ xX]\]\s+\S", line) for line in lines
            ):
                artifact = Artifact(
                    ArtifactState.MALFORMED, artifact.content, "Invalid task plan"
                )
                self._artifacts.pop(ArtifactName.TASKS, None)
                return artifact, None
            if not lines:
                artifact = Artifact(ArtifactState.EMPTY, artifact.content)
                self._artifacts.pop(ArtifactName.TASKS, None)
                return artifact, None
            return artifact, sum(
                bool(re.match(r"^\s*[-*+]\s+\[ \]", line)) for line in lines
            )

    async def estimate_size(self) -> tuple[Artifact, str | None]:
        """Read and interpret the estimate's T-shirt size."""
        async with self._lock:
            artifact = await self._artifact(ArtifactName.ESTIMATE)
            if artifact.state != ArtifactState.AVAILABLE or artifact.content is None:
                return artifact, None
            match = re.search(
                r"(?im)^##\s+T-shirt size\s*\n\s*(S|M|L|XL)\s*$", artifact.content
            )
            if match is None:
                match = re.search(
                    r"(?im)^\s*[-*]\s+\*\*T-shirt size:?\*\*\s*:?\s*(S|M|L|XL)\s*$",
                    artifact.content,
                )
            if match is None:
                artifact = Artifact(
                    ArtifactState.MALFORMED,
                    artifact.content,
                    "Missing or invalid estimate size",
                )
                self._artifacts.pop(ArtifactName.ESTIMATE, None)
                return artifact, None
            return artifact, match.group(1).upper()

    async def next_action(
        self,
        lifecycle: Lifecycle | None = None,
    ) -> str | None:
        self._ensure_current()
        from specle.lifecycle import Lifecycle

        status, _ = await self.status()
        if status is None:
            return None
        lifecycle = lifecycle or await Lifecycle.load(self.root)
        return await lifecycle.next_action(self)


class ChangeRecordCache:
    """Internal LRU cache; callers invalidate after their own writes."""

    def __init__(self) -> None:
        self._records: OrderedDict[tuple[Path, str, bool, bool], ChangeRecord] = (
            OrderedDict()
        )
        self._lock = anyio.Lock()

    async def get(
        self,
        root: Path,
        name: str,
        *,
        archived: bool = False,
        tolerant_archive_dates: bool = False,
    ) -> ChangeRecord:
        if not is_change_name(name):
            raise ValueError("Invalid change name")
        resolved = Path(str(await (await anyio.Path(root).expanduser()).resolve()))
        async with self._lock:
            key = (resolved, name, archived, tolerant_archive_dates)
            directory = (await SpeclePaths.resolve(resolved)).collection(
                archived
            ) / name
            record = self._records.get(key)
            if record is not None:
                fresh = anyio.current_time() - record._created < _TTL
                try:
                    directory_stat = await anyio.Path(directory).stat()
                    identity = (directory_stat.st_dev, directory_stat.st_ino)
                    if (
                        record._directory_identity is not None
                        and identity != record._directory_identity
                    ):
                        fresh = False
                    elif record._directory_identity is None:
                        record._directory_identity = identity
                except FileNotFoundError:
                    if record._directory_identity is not None:
                        fresh = False
                except OSError:
                    pass
                if fresh:
                    await record._refresh()
                    self._records.move_to_end(key)
                    return record
                await self._discard(resolved, name, archived=archived)
            record = ChangeRecord(
                name,
                directory,
                archived,
                tolerant_archive_dates=tolerant_archive_dates,
                root=resolved,
            )
            try:
                directory_stat = await anyio.Path(directory).stat()
                record._directory_identity = (
                    directory_stat.st_dev,
                    directory_stat.st_ino,
                )
            except OSError:
                pass
            self._records[key] = record
            if len(self._records) > _CAPACITY:
                _, evicted = self._records.popitem(last=False)
                evicted._stale = True
            return record

    async def invalidate(
        self, root: Path, name: str, *, archived: bool | None = None
    ) -> None:
        resolved = Path(str(await (await anyio.Path(root).expanduser()).resolve()))
        async with self._lock:
            await self._discard(resolved, name, archived=archived)

    async def _discard(
        self, resolved: Path, name: str, *, archived: bool | None
    ) -> None:
        """Invalidate matching entries while the cache lock is held."""
        for key in tuple(self._records):
            if (
                key[0] == resolved
                and key[1] == name
                and (archived is None or key[2] == archived)
            ):
                self._records.pop(key)._stale = True

    async def clear(self) -> None:
        async with self._lock:
            for record in self._records.values():
                record._stale = True
            self._records.clear()


record_cache = ChangeRecordCache()


class ChangeStateError(ValueError):
    """Raised when durable Specle state cannot be read safely."""


@dataclass(frozen=True, slots=True)
class ChangeStateSnapshot:
    """A buffered view of durable records and optional local selection."""

    active: tuple[ChangeRecord, ...]
    archived: tuple[ChangeRecord, ...]
    active_issues: tuple[ChangeIssue, ...]
    archived_issues: tuple[ChangeIssue, ...]
    selected_name: str | None
    diagnostics: tuple[str, ...]


async def _read_current_change(
    path: anyio.Path, diagnostics: list[str], *, listing: bool = False
) -> str | None:
    try:
        contents = await read_regular_text(path)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        diagnostics.append(f"{path}: unreadable selector: {error}")
        return None
    lines = contents.splitlines()
    if (
        len(lines) != 1
        or (listing and any(c in lines[0] for c in ("/", "\\", "\x00")))
        or (not listing and not is_change_name(lines[0]))
    ):
        diagnostics.append(f"{path}: expected one stable change name")
        return None
    return lines[0]


def _report_duplicate_names(
    records: list[ChangeRecord | ChangeIssue], diagnostics: list[str]
) -> None:
    seen: set[str] = set()
    for record in records:
        identity = unicodedata.normalize("NFC", record.name).casefold()
        if identity in seen:
            diagnostics.append(f"duplicate change name: {record.name}")
        seen.add(identity)


async def read_change_state(
    target_directory: Path, *, tolerant_archive_dates: bool = False
) -> ChangeStateSnapshot:
    return await ChangeRecord.snapshot(
        target_directory, tolerant_archive_dates=tolerant_archive_dates
    )


async def resolve_change(
    snapshot: ChangeStateSnapshot, name: str, *, allow_archived: bool = False
) -> ChangeRecord:
    return await ChangeRecord.resolve(snapshot, name, allow_archived=allow_archived)
