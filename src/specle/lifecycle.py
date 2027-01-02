"""Runtime validation built on the shared managed-inventory lifecycle graph."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.resources import as_file
from pathlib import Path

import anyio

from specle.change_record import MISSING_PAUSE_REF, ArtifactState
from specle.change_state import (
    ChangeRecord,
    ChangeStateError,
    ChangeStateSnapshot,
    refresh_record,
)
from specle.file_reading import read_regular_text
from specle.inventory import (
    LifecycleDiagnostic,
    SkillMetadata,
    packaged_distribution_root,
    read_installed_lifecycle,
    scan_managed_inventory,
)
from specle.paths import ArtifactName, SpeclePaths
from specle.shared_control import managed_agents_root
from specle.state_enums import (
    SELECTED_CHANGE_KINDS,
    SIDECAR_KINDS,
    ChangeKind,
    ChangeStatus,
    ManagedSkill,
    ReviewReadiness,
)

CONCURRENT_DELIVERY = "with-related-change"
PAUSE_RECOVERY_FIELDS = (
    "worktree",
    "branch",
    "pause_base",
    "head",
    "phase",
)


def is_semantically_valid_pause_marker(
    name: str, status: dict[str, object], marker: dict[str, object]
) -> bool:
    """Require a marker to match an eligible record's durable identity and state."""
    return (
        status.get("kind") in {*SELECTED_CHANGE_KINDS, *SIDECAR_KINDS}
        and marker.get("spec") == name
        and marker.get("lifecycle_status") == status.get("status")
    )


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    """One buffered read of durable state used by validation and reporting."""

    state: ChangeStateSnapshot
    diagnostics: tuple[LifecycleDiagnostic, ...]


@dataclass(frozen=True, slots=True)
class PauseMarkerReport:
    """One marker's shared, read-only reporting state."""

    present: bool
    suspended: bool
    diagnostic: str | None


async def pause_marker_report(
    record: ChangeRecord, diagnostics: Iterable[LifecycleDiagnostic]
) -> PauseMarkerReport:
    """Classify a marker for reports using local and parent-sidecar validity."""
    if record.archived:
        return PauseMarkerReport(False, False, None)
    marker, marker_diagnostic = await record.pause_marker()
    if marker_diagnostic is not None:
        return PauseMarkerReport(True, False, marker_diagnostic)
    if marker is None:
        return PauseMarkerReport(False, False, None)
    status = (await record.status())[0] or {}
    if not is_semantically_valid_pause_marker(record.name, status, marker):
        return PauseMarkerReport(True, False, "invalid pause marker semantics")
    marker_path = str(record.directory / ArtifactName.PAUSED)
    group_diagnostic = next(
        (
            diagnostic.message
            for diagnostic in diagnostics
            if diagnostic.code == "invalid-pause-marker"
            and marker_path in diagnostic.message
        ),
        None,
    )
    if group_diagnostic is not None:
        return PauseMarkerReport(True, False, group_diagnostic)
    return PauseMarkerReport(True, True, None)


class Lifecycle:
    """Own the routing graph derived from managed skill declarations."""

    def __init__(self, skills: tuple[SkillMetadata, ...], root: Path) -> None:
        self._paths = SpeclePaths(root)
        self._skills = skills
        self._edges = tuple(
            (skill.name, transition)
            for skill in skills
            if skill.lifecycle is not None
            for transition in skill.lifecycle.transitions
        )
        self._routes = tuple(
            sorted(
                (
                    (route.priority, ManagedSkill.from_string(skill.name), route)
                    for skill in skills
                    if skill.lifecycle is not None
                    for route in skill.lifecycle.routes
                ),
                key=lambda entry: entry[0],
            )
        )

    @classmethod
    async def load(cls, root: Path) -> Lifecycle:
        instance = cls(await load_lifecycle_skills(root), root)
        instance._paths = await SpeclePaths.resolve(root)
        return instance

    async def next_action(
        self,
        record: ChangeRecord,
    ) -> ManagedSkill | None:
        """Resolve the next action through graph routes and transition edges."""
        current, diagnostic = await record.status()
        if current is None:
            if diagnostic == MISSING_PAUSE_REF and not record.archived:
                return ManagedSkill.ACTIVATE
            return None
        raw_kind, raw_status = current.get("kind"), current.get("status")
        if not isinstance(raw_kind, str) or not isinstance(raw_status, str):
            return None
        kind, status = (
            ChangeKind.from_string(raw_kind),
            ChangeStatus.from_string(raw_status),
        )
        if kind is None or status is None or not kind.is_workflow_kind():
            return None
        marker, marker_diagnostic = (
            (None, None) if record.archived else await record.pause_marker()
        )
        if marker_diagnostic is not None:
            return None
        if marker is not None and not record.archived:
            if is_semantically_valid_pause_marker(
                record.name, current, marker
            ) and kind in {
                *SELECTED_CHANGE_KINDS,
                *SIDECAR_KINDS,
            }:
                diagnostics = await validate_runtime_records(
                    self._paths.workspace, self._skills
                )
                report = await pause_marker_report(record, diagnostics)
                if report.suspended:
                    return ManagedSkill.ACTIVATE
            return None
        selected = await self._is_selected(record.name)
        if (
            not record.archived
            and (
                kind in {*SELECTED_CHANGE_KINDS, *SIDECAR_KINDS}
                or (kind == ChangeKind.SPIKE and status == ChangeStatus.COMPLETE)
            )
            and status in {ChangeStatus.COMPLETE, ChangeStatus.CANCELLED}
        ):
            if status == ChangeStatus.CANCELLED:
                return ManagedSkill.SYNC
            completed = anyio.Path(record.directory) / ".completed.json"
            return (
                ManagedSkill.SYNC
                if await completed.is_file()
                else ManagedSkill.COMPLETE
            )
        if not record.archived and status == ChangeStatus.CANCELLED:
            return ManagedSkill.CANCEL
        for _, action, route in self._routes:
            if (
                action is None
                or status not in route.statuses
                or kind not in route.kinds
            ):
                continue
            for condition in route.conditions:
                if not await self._matches(condition, record, selected):
                    break
            else:
                return None if route.blocked else action
        candidates = [
            transition
            for _, transition in self._edges
            if transition.target.status == status
            and transition.target.kind in {None, kind}
            and transition.source.kind in {None, kind}
            and transition.next_skill is not None
        ]
        exact = [edge for edge in candidates if edge.target.kind == kind]
        if exact:
            candidates = exact
        same_state = [edge for edge in candidates if edge.source.status == status]
        if same_state:
            candidates = same_state
        actions = {edge.next_skill for edge in candidates}
        return next(iter(actions)) if len(actions) == 1 else None

    async def _is_selected(self, name: str) -> bool:
        """Determine selection from the worktree's current registries."""
        for path in (self._paths.current_change, self._paths.current_sidecars):
            try:
                contents = await read_regular_text(anyio.Path(path))
            except (OSError, UnicodeDecodeError):
                continue
            if name in contents.splitlines():
                return True
        return False

    async def _matches(
        self, condition: str, record: ChangeRecord, selected: bool
    ) -> bool:
        """Evaluate a declared graph predicate against selection or artifacts."""
        if condition == "always":
            return True
        if condition == "selected":
            return selected
        if condition == "unselected":
            return not selected
        if condition in {"review-actions-pending", "review-actions-blocked"}:
            readiness = await record.review_readiness()
            return readiness == (
                ReviewReadiness.READY
                if condition == "review-actions-pending"
                else ReviewReadiness.BLOCKED
            )
        if condition == "verification-handoff":
            status, _ = await record.status()
            progress = status.get("progress") if status else None
            return bool(
                status
                and _nested_status(status, "verification") not in ("fail", "failed")
                and (
                    (
                        isinstance(progress, dict)
                        and progress.get("build_complete") is True
                    )
                    or (
                        _nested_status(status, "review") == "resolved"
                        and _nested_status(status, "verification") in ("pass", "passed")
                    )
                )
            )
        if condition.startswith(("estimate-", "design-")):
            _, size = await record.estimate_size()
            if condition == "estimate-missing":
                return size is None
            if condition == "estimate-present":
                return size is not None
            if size is None:
                return False
            needed = (
                size != "S"
                and (await record.artifact(ArtifactName.DESIGN)).state
                != ArtifactState.AVAILABLE
            )
            return needed if condition == "design-needed" else not needed
        if condition in {"tasks-present", "tasks-missing"}:
            artifact, _ = await record.task_plan()
            present = artifact.state == ArtifactState.AVAILABLE
            return present if condition == "tasks-present" else not present
        if condition in {"tasks-complete", "tasks-incomplete"}:
            _, unfinished = await record.task_plan()
            return unfinished == 0 if condition == "tasks-complete" else unfinished != 0
        return False


async def load_lifecycle_skills(target: Path) -> tuple[SkillMetadata, ...]:
    """Read the project's managed lifecycle declarations or packaged defaults."""
    installed = await read_installed_lifecycle(await managed_agents_root(target))
    with as_file(await packaged_distribution_root()) as root:
        inventory = await scan_managed_inventory(root, packaged=True)
    declarations = {skill.metadata.name: skill.metadata for skill in inventory.skills}
    declarations.update({skill.name: skill for skill in installed})
    return tuple(declarations.values())


def relationship_count(status: dict[str, object], name: str, relation_type: str) -> int:
    """Count concurrent-delivery declarations matching a name and type."""
    relationships = status.get("relationships")
    if not isinstance(relationships, list):
        return 0
    return sum(
        isinstance(relationship, dict)
        and relationship.get("change") == name
        and relationship.get("type") == relation_type
        and relationship.get("delivery") == CONCURRENT_DELIVERY
        for relationship in relationships
    )


def reciprocal_relationship(
    first: dict[str, object],
    first_name: str,
    second: dict[str, object],
    second_name: str,
) -> bool:
    """Determine whether a parent and sidecar have one compatible link each."""
    first_kind, second_kind = first.get("kind"), second.get("kind")
    if not isinstance(first_kind, str) or not isinstance(second_kind, str):
        return False
    if first_kind in SELECTED_CHANGE_KINDS and second_kind in SIDECAR_KINDS:
        parent, parent_name, sidecar, sidecar_name = (
            first,
            first_name,
            second,
            second_name,
        )
    elif second_kind in SELECTED_CHANGE_KINDS and first_kind in SIDECAR_KINDS:
        parent, parent_name, sidecar, sidecar_name = (
            second,
            second_name,
            first,
            first_name,
        )
    else:
        return False

    def links_to(status: dict[str, object], name: str) -> int:
        links = status.get("relationships")
        return (
            sum(isinstance(link, dict) and link.get("change") == name for link in links)
            if isinstance(links, list)
            else 0
        )

    return (
        links_to(parent, sidecar_name) == links_to(sidecar, parent_name) == 1
        and relationship_count(parent, sidecar_name, str(sidecar["kind"])) == 1
        and relationship_count(sidecar, parent_name, "origin") == 1
    )


async def _reciprocal_relationship_count(
    sidecar: ChangeRecord, parent_name: str
) -> int:
    return relationship_count((await sidecar.status())[0] or {}, parent_name, "origin")


def _sidecar_diagnostic(
    parent: ChangeRecord, code: str, detail: str
) -> LifecycleDiagnostic:
    return LifecycleDiagnostic(
        code,
        f"{parent.directory / ArtifactName.STATUS}: {code.replace('-', ' ')}: {detail}",
    )


async def validate_runtime_records(
    target_directory: Path,
    skills: Iterable[SkillMetadata],
    snapshot: RuntimeSnapshot | None = None,
) -> tuple[LifecycleDiagnostic, ...]:
    """Validate discovered per-change records without rejecting future fields."""
    skills = tuple(skills)
    snapshot = snapshot or await read_runtime_snapshot(target_directory)
    diagnostics = list(snapshot.diagnostics)
    terminal_statuses = _terminal_statuses(skills)
    for record in (*snapshot.state.active, *snapshot.state.archived):
        try:
            record = await refresh_record(record)
        except ChangeStateError as error:
            diagnostics.append(LifecycleDiagnostic("invalid-runtime-state", str(error)))
            continue
        await _validate_record(
            (await record.status())[0] or {},
            record.directory / ArtifactName.STATUS,
            _lifecycle_statuses_for_kind(
                skills, ((await record.status())[0] or {}).get("kind")
            ),
            diagnostics,
        )
        marker, marker_diagnostic = (
            (None, None) if record.archived else await record.pause_marker()
        )
        if marker_diagnostic is not None:
            diagnostics.append(
                LifecycleDiagnostic("invalid-pause-marker", marker_diagnostic)
            )
        elif marker is not None:
            status = (await record.status())[0] or {}
            if not is_semantically_valid_pause_marker(record.name, status, marker):
                diagnostics.append(
                    _diagnostic(
                        record.directory / ArtifactName.PAUSED,
                        "invalid-pause-marker",
                        "pause marker",
                    )
                )
        status = ((await record.status())[0] or {}).get("status")
        if record.archived and status not in terminal_statuses:
            diagnostics.append(
                LifecycleDiagnostic(
                    "archived-not-complete",
                    f"{record.directory / ArtifactName.STATUS}: archived change is not terminal",
                )
            )
    await _validate_paused_sidecars(snapshot.state, diagnostics)
    await _validate_concurrent_relationships(snapshot.state, diagnostics)
    return tuple(diagnostics)


async def _validate_paused_sidecars(
    snapshot: ChangeStateSnapshot, diagnostics: list[LifecycleDiagnostic]
) -> None:
    """Validate parent-owned paused-sidecar membership and recovery facts."""
    records = {record.name: record for record in snapshot.active}
    markers: dict[str, dict[str, object]] = {}
    for name, stale_record in records.items():
        record = await refresh_record(stale_record)
        marker, diagnostic = await record.pause_marker()
        if diagnostic is None and marker is not None:
            markers[name] = marker

    statuses = {}
    for name, stale_record in records.items():
        record = await refresh_record(stale_record)
        statuses[name] = (await record.status())[0] or {}
    for name, marker in markers.items():
        kind = statuses.get(name, {}).get("kind")
        if kind in SELECTED_CHANGE_KINDS:
            sidecars = marker.get("sidecars")
            valid = isinstance(sidecars, list) and "change" not in marker
            for sidecar in sidecars if isinstance(sidecars, list) else ():
                sidecar_marker = markers.get(sidecar)
                sidecar_status = statuses.get(sidecar, {})
                if sidecar_marker is None or not is_semantically_valid_pause_marker(
                    sidecar, sidecar_status, sidecar_marker
                ):
                    valid = False
                    break
                if (
                    sidecar_marker.get("change") != name
                    or "sidecars" in sidecar_marker
                    or "detached_sidecars" in sidecar_marker
                    or any(
                        sidecar_marker.get(field) != marker.get(field)
                        for field in PAUSE_RECOVERY_FIELDS
                    )
                ):
                    valid = False
                    break
                first_build_at = sidecar_status.get("first_build_at")
                if (
                    sidecar_status.get("kind") not in SIDECAR_KINDS
                    or sidecar_marker.get("saved_status") != sidecar_status
                    or not sidecar_marker.get("restart_spec")
                    or (
                        sidecar_status.get("kind") == ChangeKind.DOCS
                        and not sidecar_marker.get("restart_requirements")
                    )
                    or not isinstance(first_build_at, (int, float))
                    or isinstance(first_build_at, bool)
                    or sidecar_marker.get("stash_ref") is not None
                ):
                    valid = False
                    break
        else:
            parent = marker.get("change")
            if kind in SIDECAR_KINDS and parent is None:
                if "sidecars" not in marker and "detached_sidecars" not in marker:
                    continue
                diagnostics.append(
                    _diagnostic(
                        records[name].directory / ArtifactName.PAUSED,
                        "invalid-pause-marker",
                        "standalone sidecar",
                    )
                )
                continue
            if not isinstance(parent, str):
                diagnostics.append(
                    _diagnostic(
                        records[name].directory / ArtifactName.PAUSED,
                        "invalid-pause-marker",
                        "sidecar change",
                    )
                )
                continue
            parent_marker = markers.get(parent)
            if parent_marker is None:
                try:
                    parent_record = await ChangeRecord.locate(
                        records[name].root, parent
                    )
                    if not parent_record.archived:
                        parent_marker, _ = await parent_record.pause_marker()
                except ChangeStateError:
                    pass
            parent_members = (
                parent_marker.get("sidecars") if parent_marker is not None else None
            )
            first_build_at = statuses[name].get("first_build_at")
            valid = (
                kind in SIDECAR_KINDS
                and "sidecars" not in marker
                and "detached_sidecars" not in marker
                and parent_marker is not None
                and parent_marker.get("spec") == parent
                and "change" not in parent_marker
                and isinstance(parent_members, list)
                and name in parent_members
                and isinstance(first_build_at, (int, float))
                and not isinstance(first_build_at, bool)
                and all(
                    marker.get(field) == parent_marker.get(field)
                    for field in PAUSE_RECOVERY_FIELDS
                )
                and marker.get("stash_ref") is None
                and marker.get("saved_status") == statuses[name]
                and bool(marker.get("restart_spec"))
                and (
                    kind != ChangeKind.DOCS or bool(marker.get("restart_requirements"))
                )
            )
        if not valid:
            diagnostics.append(
                _diagnostic(
                    records[name].directory / ArtifactName.PAUSED,
                    "invalid-pause-marker",
                    "complete parent-sidecar pause set",
                )
            )


async def _is_archived_cancelled(
    snapshot: ChangeStateSnapshot, name: str, kind: object
) -> bool:
    record = next((item for item in snapshot.archived if item.name == name), None)
    if record is None:
        return False
    status, _ = await record.status()
    return (
        status is not None
        and status.get("kind") == kind
        and status.get("status") == ChangeStatus.CANCELLED
    )


async def _validate_concurrent_relationships(
    snapshot: ChangeStateSnapshot, diagnostics: list[LifecycleDiagnostic]
) -> None:
    for records in (snapshot.active,):
        by_name = {record.name: record for record in records}
        for parent in records:
            try:
                parent = await refresh_record(parent)
            except ChangeStateError:
                continue
            if ((await parent.status())[0] or {}).get(
                "kind"
            ) not in SELECTED_CHANGE_KINDS:
                continue
            relationships = ((await parent.status())[0] or {}).get("relationships")
            if not isinstance(relationships, list):
                continue
            marker, marker_diagnostic = await parent.pause_marker()
            detached = (
                marker.get("detached_sidecars", [])
                if marker is not None and marker_diagnostic is None
                else []
            )
            for relationship in relationships:
                if not isinstance(relationship, dict):
                    continue
                if relationship.get("delivery") != CONCURRENT_DELIVERY:
                    continue
                name = relationship.get("change")
                relation_kind = relationship.get("type")
                if isinstance(detached, list) and name in detached:
                    continue
                if not isinstance(name, str) or relation_kind not in SIDECAR_KINDS:
                    diagnostics.append(
                        _sidecar_diagnostic(
                            parent, "invalid-sidecar-relationship", "relationship"
                        )
                    )
                    continue
                sidecar = by_name.get(name)
                if sidecar is None and await _is_archived_cancelled(
                    snapshot, name, relation_kind
                ):
                    continue
                if sidecar is not None:
                    try:
                        sidecar = await refresh_record(sidecar)
                    except ChangeStateError:
                        sidecar = None
                if (
                    sidecar is None
                    or ((await sidecar.status())[0] or {}).get("kind") != relation_kind
                ):
                    diagnostics.append(
                        _sidecar_diagnostic(parent, "missing-sidecar", name)
                    )
                    continue
                reciprocal_count = await _reciprocal_relationship_count(
                    sidecar, parent.name
                )
                if reciprocal_count != 1:
                    diagnostics.append(
                        _sidecar_diagnostic(
                            parent,
                            "duplicate-reciprocal-sidecar"
                            if reciprocal_count > 1
                            else "missing-reciprocal-sidecar",
                            name,
                        )
                    )
        for sidecar in records:
            try:
                sidecar = await refresh_record(sidecar)
            except ChangeStateError:
                continue
            sidecar_kind = ((await sidecar.status())[0] or {}).get("kind")
            if sidecar_kind not in SIDECAR_KINDS:
                continue
            relationships = ((await sidecar.status())[0] or {}).get("relationships")
            if not isinstance(relationships, list):
                continue
            for relationship in relationships:
                if not isinstance(relationship, dict):
                    continue
                if relationship.get("delivery") != CONCURRENT_DELIVERY:
                    continue
                parent_name = relationship.get("change")
                if (
                    not isinstance(parent_name, str)
                    or relationship.get("type") != "origin"
                ):
                    diagnostics.append(
                        _sidecar_diagnostic(
                            sidecar, "invalid-sidecar-relationship", "relationship"
                        )
                    )
                    continue
                sidecar_marker, marker_diagnostic = await sidecar.pause_marker()
                if (
                    marker_diagnostic is None
                    and sidecar_marker is not None
                    and sidecar_marker.get("change") == parent_name
                ):
                    continue
                parent = by_name.get(parent_name)
                if parent is None and any(
                    [
                        await _is_archived_cancelled(snapshot, parent_name, kind)
                        for kind in SELECTED_CHANGE_KINDS
                    ]
                ):
                    continue
                if parent is not None:
                    try:
                        parent = await refresh_record(parent)
                    except ChangeStateError:
                        parent = None
                if (
                    parent is None
                    or ((await parent.status())[0] or {}).get("kind")
                    not in SELECTED_CHANGE_KINDS
                ):
                    diagnostics.append(
                        _sidecar_diagnostic(
                            sidecar, "missing-reciprocal-parent", parent_name
                        )
                    )
                    continue
                parent_relationships = ((await parent.status())[0] or {}).get(
                    "relationships"
                )
                if not isinstance(parent_relationships, list) or not any(
                    isinstance(candidate, dict)
                    and candidate.get("change") == sidecar.name
                    and candidate.get("type") == sidecar_kind
                    and candidate.get("delivery") == CONCURRENT_DELIVERY
                    for candidate in parent_relationships
                ):
                    diagnostics.append(
                        _sidecar_diagnostic(
                            sidecar, "missing-reciprocal-parent", parent_name
                        )
                    )


async def read_runtime_snapshot(target_directory: Path) -> RuntimeSnapshot:
    """Asynchronously read durable records for validation and reporting."""
    state = await ChangeRecord.snapshot(target_directory)
    diagnostics = tuple(
        LifecycleDiagnostic("invalid-runtime-state", message)
        for message in state.diagnostics
    )
    return RuntimeSnapshot(state, diagnostics)


async def _validate_record(
    record: dict[str, object],
    path: Path,
    statuses: set[str],
    diagnostics: list[LifecycleDiagnostic],
) -> None:
    status = record.get("status")
    kind = record.get("kind")
    if not isinstance(kind, str):
        diagnostics.append(_diagnostic(path, "invalid-kind", "kind"))
    if not isinstance(status, str) or status not in statuses:
        diagnostics.append(_diagnostic(path, "invalid-status", "status"))
    if status == ChangeStatus.VERIFIED and _nested_status(
        record, "verification"
    ) not in ("pass", "passed"):
        diagnostics.append(_diagnostic(path, "missing-evidence", "verification"))
    review_status = _nested_status(record, "review")
    if status == ChangeStatus.APPROVED and review_status == "resolved":
        if not await _has_settled_resolved_review(
            path.parent / ArtifactName.REVIEW_FINDINGS
        ):
            diagnostics.append(_diagnostic(path, "missing-evidence", "review"))
    elif (
        status == ChangeStatus.APPROVED
        and review_status not in ("pass", "passed")
        and not (kind == ChangeKind.SPIKE and review_status == "not-applicable")
    ):
        diagnostics.append(_diagnostic(path, "missing-evidence", "review"))
    if status == ChangeStatus.COMMITTED:
        delivery = record.get("delivery")
        branch_delivery = ("reference", "head_branch", "target_branch")
        direct_delivery = ("branch", "commit")
        has_delivery = isinstance(delivery, dict) and any(
            all(
                isinstance(delivery.get(field), str) and delivery[field]
                for field in fields
            )
            for fields in (branch_delivery, direct_delivery)
        )
        if not has_delivery:
            diagnostics.append(_diagnostic(path, "missing-evidence", "delivery"))


def _nested_status(record: dict[str, object], name: str) -> object:
    value = record.get(name)
    return value.get("status") if isinstance(value, dict) else None


async def _has_settled_resolved_review(path: Path) -> bool:
    try:
        value = json.loads(await read_regular_text(anyio.Path(path)))
    except (FileNotFoundError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(value, dict):
        return False
    items = value.get("items")
    if not isinstance(items, list):
        return False
    return all(_is_terminal_review_item(item) for item in items)


def _is_terminal_review_item(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    decision = item.get("decision")
    if decision in {"decline", "defer", "skip", "duplicate"}:
        return True
    dispatch = item.get("dispatch")
    return (
        decision in {"accept", "vary"}
        and isinstance(dispatch, dict)
        and dispatch.get("state") in ("complete", "completed")
    )


def _lifecycle_statuses(skills: Iterable[SkillMetadata]) -> set[str]:
    statuses: set[str] = set()
    for skill in skills:
        if skill.lifecycle is None:
            continue
        statuses.update(skill.lifecycle.accepts)
        statuses.update(skill.lifecycle.creates)
        statuses.update(skill.lifecycle.terminal)
        for transition in skill.lifecycle.transitions:
            statuses.add(transition.source.status)
            statuses.add(transition.target.status)
    return statuses


def _lifecycle_statuses_for_kind(
    skills: Iterable[SkillMetadata], kind: object
) -> set[str]:
    """Return lifecycle statuses that can apply to one persisted change kind."""
    statuses = _lifecycle_statuses(skills)
    if kind != ChangeKind.SPIKE:
        statuses.discard(ChangeStatus.PAUSED)
        return statuses

    spike_statuses: set[str] = set()
    for skill in skills:
        if skill.lifecycle is None:
            continue
        for transition in skill.lifecycle.transitions:
            for state in (transition.source, transition.target):
                if state.kind == ChangeKind.SPIKE:
                    spike_statuses.add(state.status)
    terminal_statuses = _terminal_statuses(skills)
    for skill in skills:
        if skill.lifecycle is None:
            continue
        for transition in skill.lifecycle.transitions:
            if (
                transition.target.status in terminal_statuses
                and transition.source.status in spike_statuses
                and transition.source.kind in {None, ChangeKind.SPIKE}
                and transition.target.kind in {None, ChangeKind.SPIKE}
            ):
                spike_statuses.add(transition.target.status)
    return spike_statuses


def _terminal_statuses(skills: Iterable[SkillMetadata]) -> set[str]:
    """Return every lifecycle status declared terminal by installed skills."""
    return {
        status
        for skill in skills
        if skill.lifecycle is not None
        for status in skill.lifecycle.terminal
    }


def _diagnostic(path: Path, code: str, field: str) -> LifecycleDiagnostic:
    return LifecycleDiagnostic(code, f"{path}: invalid {field}")
