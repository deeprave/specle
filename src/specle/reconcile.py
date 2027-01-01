"""Analyse and recover duplicate active and archived change identities."""

import json
import math
import unicodedata
from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.change_record import (
    ArtifactState,
    ChangeRecord,
    is_change_name,
    record_cache,
)
from specle.collection_locks import collection_lock
from specle.file_writing import replace_text
from specle.lifecycle import reciprocal_relationship
from specle.paths import ArtifactName, CollectionName, SpeclePaths
from specle.state_enums import ChangeKind, ChangeStatus, ReviewDecision


class ReconcileError(ValueError):
    """The requested reconciliation cannot be performed."""


async def _selector_lock_path(root: Path) -> Path:
    directory = anyio.Path((await SpeclePaths.resolve(root)).changes)
    await directory.mkdir(parents=True, exist_ok=True)
    return Path(directory / ".lock")


@asynccontextmanager
async def _selector_guard(root: Path) -> AsyncGenerator[None]:
    async with AsyncExitStack() as stack:
        try:
            with anyio.fail_after(30):
                await stack.enter_async_context(
                    collection_lock(await _selector_lock_path(root), exclusive=True)
                )
        except TimeoutError as error:
            raise ReconcileError(
                "timed out acquiring changes collection lock"
            ) from error
        yield


def usable_status(value: object) -> bool:
    """Check only the lifecycle data required for a repair source."""
    if not isinstance(value, dict):
        return False
    kind, status = value.get("kind"), value.get("status")
    return (
        isinstance(kind, str)
        and ChangeKind.from_string(kind) is not None
        and isinstance(status, str)
        and ChangeStatus.from_string(status) is not None
    )


async def repair_status(root: Path, name: str) -> str:
    """Replace an invalid status with the valid status from its counterpart."""
    paths = await SpeclePaths.resolve(root)
    active = await _matches(paths.changes, name)
    archived = await _matches(paths.archive, name)
    if len(active) != 1 or len(archived) != 1:
        raise ReconcileError("status repair requires one active and one archived copy")
    statuses = []
    for directory in (active[0], archived[0]):
        record = await ChangeRecord.for_directory(root, Path(directory))
        artifact = await record.artifact(ArtifactName.STATUS)
        contents = artifact.content or ""
        statuses.append(await ChangeRecord.parse_status_evidence(contents.encode()))
    if usable_status(statuses[0]) == usable_status(statuses[1]):
        raise ReconcileError("status repair requires exactly one usable status")
    source_location = "active" if usable_status(statuses[0]) else "archive"
    source, target = (
        (active[0], archived[0])
        if source_location == "active"
        else (archived[0], active[0])
    )
    source_record = await ChangeRecord.for_directory(root, Path(source))
    artifact = await source_record.artifact(ArtifactName.STATUS)
    contents = artifact.content or ""
    if not usable_status(await ChangeRecord.parse_status_evidence(contents.encode())):
        raise ReconcileError(
            "source status is invalid; use other evidence to repair it"
        )
    target_file = target / ArtifactName.STATUS
    target_record = await ChangeRecord.for_directory(root, Path(target))
    target_artifact = await target_record.artifact(ArtifactName.STATUS)
    current = target_artifact.content or ""
    if usable_status(await ChangeRecord.parse_status_evidence(current.encode())):
        raise ReconcileError("target status is valid; refusing to replace it")
    await replace_text(target_file, contents)
    await record_cache.invalidate(root, target.name)
    return source_location


def identity(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


async def collisions(root: Path) -> list[dict[str, Any]]:
    """List colliding identities and existing uppercase names."""
    paths = await SpeclePaths.resolve(root)
    groups: dict[str, list[dict[str, str]]] = {}
    for location, directory in (("active", paths.changes), ("archive", paths.archive)):
        folder = anyio.Path(directory)
        if not await folder.is_dir():
            continue
        async for entry in folder.iterdir():
            if not entry.name.startswith(".") and await entry.is_dir():
                groups.setdefault(identity(entry.name), []).append(
                    {"name": entry.name, "location": location, "path": str(entry)}
                )
    return [
        {
            "name": copies[0]["name"] if len(copies) == 1 else key,
            "copies": copies,
            "invalid_names": [
                copy["name"] for copy in copies if not is_change_name(copy["name"])
            ],
        }
        for key, copies in sorted(groups.items())
        if len(copies) > 1 or any(not is_change_name(copy["name"]) for copy in copies)
    ]


async def repair_archive_names(
    root: Path,
    name: str | None = None,
    replacement: str | None = None,
    *,
    automatic: bool = True,
) -> list[str]:
    """Repair detected uppercase archive names when their destination is free."""
    async with _selector_guard(root):
        return await _repair_archive_names_locked(
            root, name, replacement, automatic=automatic
        )


async def _repair_archive_names_locked(
    root: Path, name: str | None, replacement: str | None, *, automatic: bool
) -> list[str]:
    paths = await SpeclePaths.resolve(root)
    folder = anyio.Path(paths.archive)
    if not await folder.is_dir():
        return []
    entries = [
        entry
        async for entry in folder.iterdir()
        if not entry.name.startswith(".") and await entry.is_dir()
    ]
    messages = []
    for source in entries:
        if name is not None and identity(source.name) != identity(name):
            continue
        new_name = replacement or source.name.lower()
        if source.name == new_name or not is_change_name(new_name):
            if not is_change_name(source.name):
                messages.append(
                    f"Archive name requires an explicit valid replacement: {source.name}"
                )
            continue
        if any(
            other != source and identity(other.name) == identity(new_name)
            for other in entries
        ):
            messages.append(f"Archive name collision prevents repair: {source.name}")
            continue
        if await _matches(paths.changes, source.name) or await _matches(
            paths.changes, new_name
        ):
            messages.append(f"Duplicate prevents archive name repair: {source.name}")
            continue
        changes, warnings = await _reference_updates(
            root,
            source.name,
            new_name,
            tolerate_corruption=True,
            exact=True,
            known_names=frozenset({source.name, new_name}),
        )
        if automatic and warnings:
            messages.append(
                f"Deferred archive name repair: {source.name}; references are ambiguous or unreadable"
            )
            messages.extend(warnings)
            continue
        intermediate = folder / f".reconcile-{uuid4().hex}"
        target = folder / new_name
        applied = []
        moved = False
        try:
            for file, (_, updated) in changes.items():
                await replace_text(file, updated)
                applied.append(file)
            await source.rename(intermediate)
            moved = True
            await intermediate.rename(target)
        except BaseException:
            with anyio.CancelScope(shield=True):
                if moved:
                    await intermediate.rename(source)
                for file in reversed(applied):
                    await replace_text(file, changes[file][0])
            raise
        await record_cache.invalidate(root, source.name)
        await record_cache.invalidate(root, new_name)
        for file in changes:
            if file.name == ArtifactName.STATUS:
                await record_cache.invalidate(root, file.parent.name)
        messages.append(f"Repaired archive name: {source.name} -> {new_name}")
        messages.extend(warnings)
    return messages


async def repair_name(
    root: Path, name: str, replacement: str | None = None
) -> list[str]:
    """Repair one standalone uppercase name without choosing a duplicate."""
    paths = await SpeclePaths.resolve(root)
    active = await _matches(paths.changes, name)
    archived = await _matches(paths.archive, name)
    if len(active) + len(archived) != 1:
        raise ReconcileError(
            "name repair requires one standalone change; resolve duplicates first"
        )
    source = (active + archived)[0]
    target = replacement or source.name.lower()
    if source.name == target or not is_change_name(target):
        raise ReconcileError(
            "change name needs an explicit valid replacement via --repair NAME"
        )
    if archived:
        return await repair_archive_names(root, source.name, target, automatic=False)
    warnings = await rename_active(root, source.name, target)
    return [f"Repaired active name: {source.name} -> {target}", *warnings]


async def _matches(directory: Path, name: str) -> list[anyio.Path]:
    folder = anyio.Path(directory)
    if not await folder.is_dir():
        return []
    return sorted(
        [
            entry
            async for entry in folder.iterdir()
            if identity(entry.name) == identity(name) and await entry.is_dir()
        ],
        key=lambda entry: entry.name,
    )


def _timestamp(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _is_reference_artifact(filename: str) -> bool:
    """Return whether an artifact belongs to optional supporting material."""
    return Path(filename).parts[:1] == ("references",)


def _status_detail_score(status: dict[str, Any]) -> int:
    """Score usable recorded progress and outcomes, ignoring invalid fields."""
    score = 0
    progress = status.get("progress")
    if isinstance(progress, dict):
        completed, total = progress.get("tasks_completed"), progress.get("tasks_total")
        if (
            isinstance(completed, int)
            and not isinstance(completed, bool)
            and isinstance(total, int)
            and not isinstance(total, bool)
            and 0 <= completed <= total
        ):
            score += min(completed * 3, 15)
    for field in ("verification", "review"):
        value = status.get(field)
        if isinstance(value, dict) and value.get("status") in ("pass", "resolved"):
            score += 10
    delivery = status.get("delivery")
    if isinstance(delivery, dict) and any(
        isinstance(delivery.get(key), str) and bool(delivery[key])
        for key in ("commit", "reference")
    ):
        score += 10
    if isinstance(delivery, dict):
        completion = delivery.get("completion")
        if (
            isinstance(completion, dict)
            and isinstance(completion.get("reference"), str)
            and completion["reference"].strip()
        ):
            score += 10
    return score


def _evidence_scores(
    active: dict[str, Any],
    archive: dict[str, Any],
    left: dict[str, bytes],
    right: dict[str, bytes],
    observations: dict[str, Any],
    findings: dict[str, Any],
) -> tuple[dict[str, int], dict[str, list[str]]]:
    """Rank same-change copies with explicit, bounded evidence weights."""
    ranks = {
        ChangeStatus.DEFINED: 0,
        ChangeStatus.ESTIMATED: 1,
        ChangeStatus.DESIGNED: 2,
        ChangeStatus.PLANNED: 3,
        ChangeStatus.DISTILLED: 4,
        ChangeStatus.BUILDING: 5,
        ChangeStatus.SPIKING: 5,
        ChangeStatus.PAUSED: 5,
        ChangeStatus.REVIEW_FINDINGS: 6,
        ChangeStatus.TRIAGED: 6,
        ChangeStatus.VERIFIED: 7,
        ChangeStatus.APPROVED: 8,
        ChangeStatus.COMMITTED: 9,
        ChangeStatus.COMPLETE: 12,
        ChangeStatus.CANCELLED: 12,
    }
    scores = {"active": 0, "archive": 0}
    reasons: dict[str, list[str]] = {"active": [], "archive": []}
    for label, status, files in (("active", active, left), ("archive", archive, right)):
        state = ChangeStatus.from_string(status.get("status", ""))
        if state in ranks:
            scores[label] += ranks[state] * 10
            reasons[label].append(f"lifecycle status is {state}")
        detail_score = _status_detail_score(status)
        if detail_score:
            scores[label] += detail_score
            reasons[label].insert(0, "recorded progress and outcomes")
        weights = {
            ArtifactName.STORY: 1,
            "requirements.md": 1,
            "design.md": 2,
            "estimate.md": 2,
            "capabilities.md": 2,
            "tasks.md": 2,
        }
        present = sum(bool(files.get(file, b"").strip()) for file in weights)
        scores[label] += sum(
            weight for file, weight in weights.items() if files.get(file, b"").strip()
        )
        if present:
            reasons[label].append(f"{present} planning artifacts present")
        tasks = files.get("tasks.md", b"")
        scores[label] += min(tasks.count(b"[x]") + tasks.count(b"[X]"), 2)
        decisions = sum(
            decision.is_no_action() or decision.is_followup()
            for item in findings.get(label, {}).values()
            if isinstance(item.get("decision"), str)
            and (decision := ReviewDecision.from_string(item["decision"])) is not None
        )
        scores[label] += min(decisions * 5, 15)
        if decisions:
            reasons[label].append(f"{decisions} review decisions recorded")
        corrupt = 0
        for filename, content in files.items():
            if _is_reference_artifact(filename):
                continue
            try:
                if filename.endswith(".json"):
                    json.loads(content)
                elif filename.endswith(".md"):
                    content.decode("utf-8")
            except ValueError:
                corrupt += 1
        if corrupt:
            scores[label] -= min(corrupt * 15, 45)
            reasons[label].append("corrupted artifacts")
    dates = [
        active.get("updated_at"),
        archive.get(
            "archived_at", archive.get("cancelled_at", archive.get("updated_at"))
        ),
    ]
    if (
        all(_timestamp(date) for date in dates)
        and isinstance(dates[0], (int, float))
        and isinstance(dates[1], (int, float))
        and dates[0] != dates[1]
    ):
        newer = "active" if dates[0] > dates[1] else "archive"
        scores[newer] += 1
        reasons[newer].append("later recorded update date")
    for details in observations.values():
        if "active" in details and "archive" in details:
            for field in ("bytes", "modified_at"):
                values = (details["active"][field], details["archive"][field])
                if values[0] != values[1]:
                    scores["active" if values[0] > values[1] else "archive"] += 1
            break
    return scores, reasons


async def analyse(
    root: Path,
    name: str,
) -> dict[str, Any]:
    """Report evidence for one duplicate without modifying either copy."""
    paths = await SpeclePaths.resolve(root)
    active = await _matches(paths.changes, name)
    archived = await _matches(paths.archive, name)
    if len(active) + len(archived) == 1:
        entry = (active + archived)[0]
        if not is_change_name(entry.name):
            return {
                "name": entry.name,
                "classification": "invalid-uppercase",
                "recommendation": "repair",
                "copies": [str(entry)],
                "diagnostics": ["change name is invalid"],
            }
    if len(active) > 1:
        copies = []
        for entry in active:
            files = await (
                await ChangeRecord.for_directory(root, Path(entry))
            ).artifacts()
            copies.append(
                {
                    "path": str(entry),
                    "name": entry.name,
                    "status": await ChangeRecord.parse_status_evidence(
                        files.get(str(ArtifactName.STATUS), b"")
                    ),
                    "artifacts": sorted(files),
                }
            )
        references, errors = await _reference_updates(
            root, name, name, tolerate_corruption=True
        )
        result = {
            "name": name,
            "classification": "active-collision",
            "active_copies": copies,
            "archive_copies": [str(entry) for entry in archived],
            "recommendation": "select-active-copy-and-rename",
            "references": sorted(str(path) for path in references),
            "diagnostics": errors
            + [
                "Multiple copies require choosing an exact active name to rename; inspect references before updating."
            ],
        }
        return result
    if len(archived) > 1:
        return {
            "name": name,
            "classification": "archive-collision",
            "active_copies": [
                {"path": str(entry), "name": entry.name} for entry in active
            ],
            "archive_copies": [str(entry) for entry in archived],
            "recommendation": "resolve-archive-copies-manually",
            "diagnostics": [
                "Multiple archive copies require manual inspection and resolution before reconciliation."
            ],
        }
    if len(active) != 1 or len(archived) != 1:
        raise ReconcileError(
            "expected one active and one archived change with this identity"
        )
    try:
        active_record = await ChangeRecord.for_directory(root, Path(active[0]))
        archive_record = await ChangeRecord.for_directory(root, Path(archived[0]))
        left = await active_record.artifacts()
        right = await archive_record.artifacts()
    except OSError as error:
        raise ReconcileError(f"unable to compare change artifacts: {error}") from error
    active_status = await ChangeRecord.parse_status_evidence(
        left.get(str(ArtifactName.STATUS), b"")
    )
    archive_status = await ChangeRecord.parse_status_evidence(
        right.get(str(ArtifactName.STATUS), b"")
    )
    classification = "uncertain"
    if active_status and archive_status:
        kind_a, kind_b = active_status.get("kind"), archive_status.get("kind")
        created_a, created_b = (
            active_status.get("created_at"),
            archive_status.get("created_at"),
        )
        valid_kinds = (
            isinstance(kind_a, str)
            and ChangeKind.from_string(kind_a)
            and isinstance(kind_b, str)
            and ChangeKind.from_string(kind_b)
        )
        if (valid_kinds and kind_a != kind_b) or (
            _timestamp(created_a) and _timestamp(created_b) and created_a != created_b
        ):
            classification = "different-identities"
        elif (
            valid_kinds
            and _timestamp(created_a)
            and _timestamp(created_b)
            and created_a == created_b
        ):
            archived_state = archive_status.get("status")
            current_state = active_status.get("status")
            terminal = (
                ChangeStatus.from_string(archived_state)
                if isinstance(archived_state, str)
                else None
            )
            active_state = (
                ChangeStatus.from_string(current_state)
                if isinstance(current_state, str)
                else None
            )
            archived_at = archive_status.get(
                "archived_at",
                archive_status.get("cancelled_at", archive_status.get("updated_at")),
            )
            updated_at = active_status.get("updated_at")
            later_active = (
                _timestamp(archived_at)
                and _timestamp(updated_at)
                and isinstance(archived_at, (int, float))
                and isinstance(updated_at, (int, float))
                and updated_at > archived_at
            )
            if (
                terminal
                and terminal.is_terminal()
                and active_state
                and not active_state.is_terminal()
                and not later_active
            ):
                classification = "archive-authoritative"
    shared = set(left) & set(right)
    if left == right and active_status is not None:
        classification = "archive-authoritative"
    different = sorted(
        key for key in shared if key != ArtifactName.STATUS and left[key] != right[key]
    )
    diagnostics = []
    for label, files in (("active", left), ("archive", right)):
        for filename, content in files.items():
            if (
                filename.endswith(".json")
                and filename != ArtifactName.STATUS
                and not _is_reference_artifact(filename)
            ):
                try:
                    json.loads(content)
                except ValueError:
                    diagnostics.append(
                        f"{label} artifact {filename} is malformed; repair or replace it using valid evidence"
                    )
    for label, status in (("active", active_status), ("archive", archive_status)):
        if status is None:
            diagnostics.append(
                f"{label} status is missing or malformed; replace or repair it using valid evidence"
            )
        else:
            kind = status.get("kind")
            if not isinstance(kind, str) or ChangeKind.from_string(kind) is None:
                diagnostics.append(f"{label} kind is unavailable or invalid")
            if not _timestamp(status.get("created_at")):
                diagnostics.append(f"{label} creation date is unavailable or invalid")
            if not _timestamp(status.get("updated_at")):
                diagnostics.append(f"{label} update date is unavailable or invalid")
    references, reference_errors = await _reference_updates(
        root, name, name, tolerate_corruption=True
    )
    diagnostics.extend(reference_errors)
    observations = {}
    for key in sorted(set(left) | set(right)):
        if _is_reference_artifact(key):
            continue
        if key in shared and left[key] == right[key]:
            continue
        details = {}
        for label, directory, files in (
            ("active", active[0], left),
            ("archive", archived[0], right),
        ):
            if key in files:
                stat = await (directory / key).stat()
                details[label] = {
                    "bytes": len(files[key]),
                    "modified_at": stat.st_mtime,
                }
        observations[key] = details
    findings = {}
    review_sources: dict[str, set[str]] = {}
    for label, files in (("active", left), ("archive", right)):
        if "review-findings.json" not in files:
            findings[label] = {}
            review_sources[label] = set()
            continue
        try:
            data = json.loads(files["review-findings.json"])
            review_sources[label] = {
                source["id"]
                for source in data.get("sources", [])
                if isinstance(source, dict) and isinstance(source.get("id"), str)
            }
            findings[label] = {
                item["id"]: item
                for item in data.get("items", [])
                if isinstance(item, dict) and isinstance(item.get("id"), str)
            }
        except (KeyError, ValueError, AttributeError, TypeError):
            pass
    revision_candidates = set()
    for label, other in (("active", "archive"), ("archive", "active")):
        old_sources, new_sources = (
            review_sources.get(other, set()),
            review_sources.get(label, set()),
        )
        if not old_sources or not old_sources < new_sources:
            continue
        added_sources = new_sources - old_sources
        for item in findings.get(label, {}).values():
            dispatch = item.get("dispatch")
            refs = item.get("source_ids")
            if (
                isinstance(item.get("decision"), str)
                and (decision := ReviewDecision.from_string(item["decision"]))
                is not None
                and decision.is_followup()
                and isinstance(refs, list)
                and any(isinstance(ref, str) and ref in added_sources for ref in refs)
                and isinstance(dispatch, dict)
                and dispatch.get("workflow") == "revise"
                and dispatch.get("execution") == "in-place"
            ):
                revision_candidates.add(label)
                break
    findings_difference: dict[str, Any] = (
        {
            f"{label}_only": sorted(findings[label].keys() - findings[other].keys())
            for label, other in (("active", "archive"), ("archive", "active"))
        }
        if len(findings) == 2
        else {}
    )
    if len(findings) == 2:
        findings_difference["changed"] = sorted(
            key
            for key in findings["active"].keys() & findings["archive"].keys()
            if findings["active"][key] != findings["archive"][key]
        )
    scores, reasons = _evidence_scores(
        active_status or {}, archive_status or {}, left, right, observations, findings
    )
    if len(revision_candidates) == 1:
        revision = next(iter(revision_candidates))
        scores[revision] += 100
        reasons[revision].insert(0, "later review and revision recorded")
    left_label = "active" if scores["active"] > scores["archive"] else "archive"
    right_label = "archive" if left_label == "active" else "active"
    ordered_files = {"active": left, "archive": right}
    comparison = []
    for filename in sorted(set(ArtifactName) | set(left) | set(right)):
        first, second = (
            ordered_files[left_label].get(filename),
            ordered_files[right_label].get(filename),
        )
        if _is_reference_artifact(filename):
            if first is None:
                outcome = f"missing left ({len(second or b'')} bytes)"
            elif second is None:
                outcome = f"missing right ({len(first)} bytes)"
            elif len(first) == len(second):
                outcome = f"both {len(first)} bytes"
            else:
                outcome = f"left {len(first)} bytes / right {len(second)} bytes"
        elif first is None and second is None:
            outcome = "missing both"
        elif first is None:
            outcome = "missing left"
        elif second is None:
            outcome = "missing right"
        elif first == second:
            outcome = "identical"
        else:
            try:
                before, after = (
                    first.decode("utf-8").splitlines(keepends=True),
                    second.decode("utf-8").splitlines(keepends=True),
                )
            except UnicodeDecodeError:
                outcome = "unavailable"
            else:
                added = removed = 0
                for tag, i1, i2, j1, j2 in SequenceMatcher(
                    None, before, after, autojunk=False
                ).get_opcodes():
                    if tag != "equal":
                        removed += i2 - i1
                        added += j2 - j1
                outcome = f"+{added} -{removed}"
        comparison.append({"artifact": filename, "outcome": outcome})
    reason = "Identity or available evidence is insufficient to choose a winner."
    if classification == "different-identities":
        reason = "The records have conflicting identity evidence."
    elif left == right and active_status is not None:
        classification = "archive-authoritative"
        reason = "The records are identical; retain the archive."
    elif active_status is not None and archive_status is not None:
        a_kind, b_kind = active_status.get("kind"), archive_status.get("kind")
        a_created, b_created = (
            active_status.get("created_at"),
            archive_status.get("created_at"),
        )
        same_identity = (
            isinstance(a_kind, str)
            and ChangeKind.from_string(a_kind) is not None
            and a_kind == b_kind
            and _timestamp(a_created)
            and _timestamp(b_created)
            and a_created == b_created
        )
        if same_identity:
            structural_change = bool(findings_difference.get("changed")) or any(
                file in left and file in right and left[file] != right[file]
                for file in (
                    ArtifactName.STORY,
                    "requirements.md",
                    "estimate.md",
                    "design.md",
                    "capabilities.md",
                    "tasks.md",
                )
            )
            equal_status_evidence = active_status.get("status") == archive_status.get(
                "status"
            ) and _status_detail_score(active_status) == _status_detail_score(
                archive_status
            )
            undecided_difference = any(
                not isinstance(findings[label][item_id].get("decision"), str)
                or ReviewDecision.from_string(findings[label][item_id]["decision"])
                is None
                for label in ("active", "archive")
                for item_id in findings_difference.get(f"{label}_only", [])
            )
            undirected_changes = (
                (structural_change or undecided_difference)
                and equal_status_evidence
                and not revision_candidates
            )
            if (
                0 < abs(scores["active"] - scores["archive"]) < 3
            ) or undirected_changes:
                classification = "uncertain"
                reason = "Evidence is close or conflicts; inspect both records before choosing."
            else:
                winner = "active" if scores["active"] > scores["archive"] else "archive"
                classification = f"{winner}-authoritative"
                reason = (
                    "Evidence scores are equal; retain the archive."
                    if scores["active"] == scores["archive"]
                    else "; ".join(reasons[winner][:2]) or "More complete evidence."
                )
    elif active_status is None and archive_status is not None:
        reason = (
            "The active status is unusable; the archive has usable status evidence."
        )
    elif archive_status is None and active_status is not None:
        reason = "The archive status is unusable; the active copy has usable status evidence."
    return {
        "name": name,
        "classification": classification,
        "reason": reason,
        "diagnostics": diagnostics,
        "observations": observations,
        "comparison": {
            "left": left_label,
            "right": right_label,
            "artifacts": comparison,
        },
        "findings_difference": findings_difference,
        "active": {"path": str(active[0]), "status": active_status},
        "archive": {"path": str(archived[0]), "status": archive_status},
        "artifacts": {
            "identical": sorted(
                key
                for key in shared
                if key != ArtifactName.STATUS and left[key] == right[key]
            ),
            "different": different,
            "active_only": sorted(set(left) - set(right)),
            "archive_only": sorted(set(right) - set(left)),
        },
        "recommendation": "keep-archive"
        if classification == "archive-authoritative"
        or (active_status is None and archive_status is not None)
        else "keep-active"
        if classification == "active-authoritative"
        or (archive_status is None and active_status is not None)
        else "rename-active"
        if classification == "different-identities"
        else "user-decision",
        "references": sorted(str(path) for path in references),
    }


async def _remove_tree(path: anyio.Path) -> None:
    async for entry in path.iterdir():
        if await entry.is_dir() and not await entry.is_symlink():
            await _remove_tree(entry)
        else:
            await entry.unlink()
    await path.rmdir()


async def keep_archive(root: Path, name: str) -> list[str]:
    """Keep the archive and report unique files removed with the active copy."""
    async with _selector_guard(root):
        return await _keep_archive_locked(root, name)


async def _keep_archive_locked(root: Path, name: str) -> list[str]:
    report = await analyse(root, name)
    if "active" not in report or "archive" not in report:
        raise ReconcileError(
            "multiple copies require manual inspection before choosing which to keep"
        )
    active = anyio.Path(report["active"]["path"])
    archive = anyio.Path(report["archive"]["path"])
    record = await ChangeRecord.for_directory(root, Path(active))
    snapshot = await record.artifacts()
    staged = active.parent / f".reconcile-{uuid4().hex}"
    selectors: dict[anyio.Path, str] = {}
    moved = False
    try:
        await active.rename(staged)
        moved = True
        paths = await SpeclePaths.resolve(root)
        for selector in (
            anyio.Path(paths.current_change),
            anyio.Path(paths.current_sidecars),
        ):
            try:
                original = await selector.read_text()
            except FileNotFoundError:
                continue
            lines = original.splitlines()
            remaining = [
                line for line in lines if identity(line) != identity(active.name)
            ]
            if len(remaining) == len(lines):
                continue
            selectors[selector] = original
            if remaining:
                await replace_text(selector, "\n".join(remaining) + "\n")
            else:
                await selector.unlink()
        await _remove_tree(staged)
    except BaseException:
        with anyio.CancelScope(shield=True):
            if moved:
                await staged.mkdir(parents=True, exist_ok=True)
                for relative, contents in snapshot.items():
                    restored = staged / relative
                    await restored.parent.mkdir(parents=True, exist_ok=True)
                    await restored.write_bytes(contents)
                await staged.rename(active)
            for selector, original in selectors.items():
                await replace_text(selector, original)
        raise
    await record_cache.invalidate(root, active.name)
    await record_cache.invalidate(root, archive.name)
    return report["artifacts"]["active_only"]


async def keep_active(root: Path, name: str) -> list[str]:
    report = await analyse(root, name)
    if "active" not in report or "archive" not in report:
        raise ReconcileError(
            "multiple copies require manual inspection before choosing which to keep"
        )
    archive = anyio.Path(report["archive"]["path"])
    record = await ChangeRecord.for_directory(root, Path(archive))
    snapshot = await record.artifacts()
    staged = archive.parent / f".reconcile-{uuid4().hex}"
    await archive.rename(staged)
    try:
        await _remove_tree(staged)
    except BaseException:
        with anyio.CancelScope(shield=True):
            await staged.mkdir(parents=True, exist_ok=True)
            for relative, contents in snapshot.items():
                restored = staged / relative
                await restored.parent.mkdir(parents=True, exist_ok=True)
                await restored.write_bytes(contents)
            await staged.rename(archive)
        raise
    await record_cache.invalidate(root, archive.name)
    return report["artifacts"]["archive_only"]


async def _reference_updates(
    root: Path,
    name: str,
    replacement: str,
    *,
    tolerate_corruption: bool = False,
    exact: bool = False,
    known_names: frozenset[str] = frozenset(),
    reciprocal_names: frozenset[str] | None = None,
    source_status: dict[str, object] | None = None,
) -> tuple[dict[anyio.Path, tuple[str, str]], list[str]]:
    paths = await SpeclePaths.resolve(root)
    changes: dict[anyio.Path, tuple[str, str]] = {}
    errors: list[str] = []

    def matches(value: str, file: anyio.Path) -> bool:
        if exact and value != name:
            if identity(value) == identity(name) and value not in known_names:
                errors.append(f"ambiguous reference {value!r} in {file}")
            return False
        return identity(value) == identity(name)

    folder = anyio.Path(paths.changes)
    if await folder.is_dir():
        async for directory in folder.iterdir():
            if directory.name.startswith(".") or not await directory.is_dir():
                continue
            if await directory.is_symlink() or await directory.is_junction():
                raise ReconcileError(
                    f"cannot inspect linked change directory: {directory}"
                )
            file = directory / ArtifactName.STATUS
            record = await ChangeRecord.for_directory(root, Path(directory))
            artifact = await record.artifact(ArtifactName.STATUS)
            if artifact.state == ArtifactState.MISSING:
                if tolerate_corruption:
                    errors.append(
                        f"missing active status: {file}; repair or replace it"
                    )
                continue
            contents = artifact.content or ""
            status = await ChangeRecord.parse_status_evidence(contents.encode())
            if artifact.state == ArtifactState.UNREADABLE or status is None:
                if tolerate_corruption:
                    errors.append(
                        f"cannot inspect active references in {file}; repair or replace corrupted status"
                    )
                    continue
                raise ReconcileError(f"cannot inspect active references: {file}")
            if not isinstance(status, dict):
                if tolerate_corruption:
                    errors.append(
                        f"invalid active status: {file}; repair or replace corrupted status"
                    )
                    continue
                raise ReconcileError(f"invalid active status: {file}")
            matched = False
            dependencies = status.get("dependencies")
            if isinstance(dependencies, list):
                for index, value in enumerate(dependencies):
                    if isinstance(value, str) and matches(value, file):
                        if reciprocal_names is None:
                            dependencies[index] = replacement
                            matched = True
                        else:
                            errors.append(f"ambiguous dependency in {file}")
            relationships = status.get("relationships")
            if isinstance(relationships, list):
                for item in relationships:
                    if (
                        isinstance(item, dict)
                        and isinstance(item.get("change"), str)
                        and matches(item["change"], file)
                    ):
                        if reciprocal_names is None or (
                            identity(directory.name) in reciprocal_names
                            and source_status is not None
                            and reciprocal_relationship(
                                source_status, name, status, directory.name
                            )
                        ):
                            item["change"] = replacement
                            matched = True
                        else:
                            invalid_kinds = []
                            for candidate in (status, source_status):
                                if candidate is None:
                                    continue
                                kind = candidate.get("kind")
                                if (
                                    not isinstance(kind, str)
                                    or ChangeKind.from_string(kind) is None
                                ):
                                    invalid_kinds.append(
                                        json.dumps(kind, ensure_ascii=True)
                                    )
                            detail = (
                                "; kind: " + ", ".join(invalid_kinds)
                                if invalid_kinds
                                else ""
                            )
                            errors.append(f"ambiguous relationship in {file}{detail}")
            if matched:
                changes[file] = (contents, json.dumps(status, indent=2) + "\n")
    for raw in (paths.current_change, paths.current_sidecars):
        file = anyio.Path(raw)
        try:
            contents = await file.read_text()
        except FileNotFoundError:
            continue
        lines = contents.splitlines()
        matched_lines = [matches(line, file) for line in lines]
        if any(matched_lines):
            changes[file] = (
                contents,
                "\n".join(
                    replacement if matched else line
                    for line, matched in zip(lines, matched_lines, strict=True)
                )
                + ("\n" if contents.endswith("\n") else ""),
            )
    return changes, errors


async def rename_active(root: Path, name: str, new_name: str) -> list[str]:
    """Rename the active record and its live catalog references."""
    paths = await SpeclePaths.resolve(root)
    sessions = anyio.Path(paths.root) / "sessions"
    if await sessions.is_symlink() or await sessions.is_junction():
        raise ReconcileError(
            f"cannot rename through a linked session directory: {sessions}"
        )
    for lock_file in (
        paths.archive / ".lock",
        paths.capability / ".lock",
        paths.changes / ".lock",
        paths.root / "context.lock",
        Path(sessions / ".lock"),
    ):
        if await anyio.Path(lock_file).is_symlink():
            raise ReconcileError(f"cannot use linked rename lock: {lock_file}")
    async with AsyncExitStack() as stack:
        try:
            with anyio.fail_after(30):
                for directory in (paths.archive, paths.capability, paths.changes):
                    if (
                        await anyio.Path(directory).is_symlink()
                        or await anyio.Path(directory).is_junction()
                    ):
                        raise ReconcileError(
                            f"cannot rename through a linked collection: {directory}"
                        )
                    await anyio.Path(directory).mkdir(parents=True, exist_ok=True)
                    await stack.enter_async_context(
                        collection_lock(directory / ".lock", exclusive=True)
                    )
                await stack.enter_async_context(
                    collection_lock(paths.root / "context.lock", exclusive=True)
                )
        except TimeoutError as error:
            raise ReconcileError("timed out acquiring rename locks") from error
        if await sessions.is_dir():
            await stack.enter_async_context(
                AsyncFileLock(
                    str(sessions / ".lock"),
                    run_in_executor=False,
                    preserve_lock_file=True,
                )
            )
        return await _rename_active_locked(root, name, new_name)


async def _rename_active_locked(root: Path, name: str, new_name: str) -> list[str]:
    if not is_change_name(new_name):
        raise ReconcileError("invalid new change name")
    report = await analyse(root, name)
    paths = await SpeclePaths.resolve(root)
    if report["classification"] == "invalid-uppercase":
        source = anyio.Path(report["copies"][0])
        if source.parent.name != CollectionName.CHANGES:
            raise ReconcileError(
                "the invalid name is archived; an archive rename action is required"
            )
    elif report["classification"] == "active-collision":
        candidates = [item for item in report["active_copies"] if item["name"] == name]
        if len(candidates) != 1:
            raise ReconcileError("specify the exact active name to rename")
        source = anyio.Path(candidates[0]["path"])
    elif report["classification"] == "archive-collision":
        raise ReconcileError(
            "multiple copies require manual inspection before renaming"
        )
    else:
        source = anyio.Path(report["active"]["path"])
    if await source.is_symlink() or await source.is_junction():
        raise ReconcileError(f"cannot rename a linked change record: {source}")
    from specle.rename import _extra_live_updates, _git_worktrees, _preflight_rename

    sessions = anyio.Path(paths.root) / "sessions"
    shared = await _preflight_rename(
        root, paths, source, await _git_worktrees(root), sessions
    )
    existing = await _matches(paths.changes, new_name) + await _matches(
        paths.archive, new_name
    )
    if any(str(entry) != str(source) for entry in existing):
        raise ReconcileError("new change name already exists")
    target = source.parent / new_name
    collision = report["classification"] == "active-collision"
    names = (
        frozenset(item["name"] for item in report["active_copies"])
        if collision
        else frozenset()
    )
    reciprocal_names = None
    source_status = report.get("active", {}).get("status")
    if collision:
        source_status = next(
            item["status"]
            for item in report["active_copies"]
            if item["name"] == source.name
        )
    archive_copies = report.get("archive_copies", []) if collision else []
    if "archive" in report or archive_copies:

        def related(status: object) -> set[str]:
            if not isinstance(status, dict) or not isinstance(
                status.get("relationships"), list
            ):
                return set()
            return {
                identity(item["change"])
                for item in status["relationships"]
                if isinstance(item, dict) and isinstance(item.get("change"), str)
            }

        archive_status = None
        if "archive" in report:
            archive_status = report["archive"]["status"]
        elif len(archive_copies) == 1:
            archive_record = await ChangeRecord.for_directory(
                root, Path(archive_copies[0])
            )
            status_artifact = await archive_record.artifact(ArtifactName.STATUS)
            archive_status = await ChangeRecord.parse_status_evidence(
                (status_artifact.content or "").encode()
            )
        archive_relationships = (
            archive_status.get("relationships")
            if isinstance(archive_status, dict)
            else None
        )
        archive_evidence_available = isinstance(archive_relationships, list) and all(
            isinstance(item, dict)
            and isinstance(item.get("change"), str)
            and is_change_name(item["change"].lower())
            and isinstance(item.get("type"), str)
            and bool(item["type"])
            for item in archive_relationships
        )
        reciprocal_names = frozenset(
            related(source_status) - related(archive_status)
            if archive_evidence_available
            else ()
        )
    changes, warnings = await _reference_updates(
        root,
        source.name,
        new_name,
        exact=collision,
        known_names=names,
        reciprocal_names=reciprocal_names,
        source_status=source_status,
    )
    changes.update(
        await _extra_live_updates(paths, source.name, new_name, exact=collision)
    )
    if shared:
        changes.pop(anyio.Path(paths.current_change), None)
        changes.pop(anyio.Path(paths.current_sidecars), None)
    reservation = source / ".reservation.json"
    if await reservation.exists() or await reservation.is_symlink():
        if await reservation.is_symlink():
            raise ReconcileError(f"cannot update linked reservation: {reservation}")
        original = await reservation.read_text()
        value = json.loads(original)
        if not isinstance(value, dict) or value.get("spec") != source.name:
            raise ReconcileError(f"invalid reservation: {reservation}")
        value["spec"] = new_name
        changes[reservation] = (original, json.dumps(value, indent=2) + "\n")
    old_session = sessions / f"{source.name}.json"
    new_session = sessions / f"{new_name}.json"
    session_original = None
    session_updated = None
    if await old_session.exists() or await old_session.is_symlink():
        if (
            await old_session.is_symlink()
            or await new_session.exists()
            or await new_session.is_symlink()
        ):
            raise ReconcileError("new session association already exists or is linked")
        session_original = await old_session.read_text()
        session = json.loads(session_original)
        if not isinstance(session, dict) or session.get("spec") != source.name:
            raise ReconcileError(f"invalid session association: {old_session}")
        session["spec"] = new_name
        session["revision"] = uuid4().hex
        session_updated = json.dumps(session, indent=2) + "\n"
    for file in changes:
        if await file.is_symlink():
            raise ReconcileError(f"cannot update linked reference: {file}")
    applied: list[anyio.Path] = []
    moved = False
    session_moved = False
    try:
        for file, (_, updated) in changes.items():
            await replace_text(file, updated)
            applied.append(file)
        if session_updated is not None:
            await replace_text(old_session, session_updated)
            await old_session.rename(new_session)
            session_moved = True
        if identity(source.name) == identity(new_name):
            intermediate = source.parent / f".reconcile-{uuid4().hex}"
            await source.rename(intermediate)
            try:
                await intermediate.rename(target)
            except BaseException:
                await intermediate.rename(source)
                raise
        else:
            await source.rename(target)
        moved = True
    except BaseException:
        with anyio.CancelScope(shield=True):
            if moved:
                await target.rename(source)
            if session_moved:
                await new_session.rename(old_session)
            if session_original is not None:
                await replace_text(old_session, session_original)
            for file in reversed(applied):
                await replace_text(file, changes[file][0])
        raise
    await record_cache.invalidate(root, source.name)
    await record_cache.invalidate(root, new_name)
    for file in changes:
        if file.name == ArtifactName.STATUS:
            await record_cache.invalidate(root, file.parent.name)
    return warnings
