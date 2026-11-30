"""Runtime validation built on the shared managed-inventory lifecycle graph."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.resources import as_file
from pathlib import Path

import anyio

from specle.change_state import (
    ChangeStateError,
    ChangeStateSnapshot,
    SpecRecord,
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
from specle.state_enums import SIDECAR_KINDS, ChangeKind, ChangeStatus, ManagedSkill

CONCURRENT_DELIVERY = "with-related-change"


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    """One buffered read of durable state used by validation and reporting."""

    state: ChangeStateSnapshot
    diagnostics: tuple[LifecycleDiagnostic, ...]


class Lifecycle:
    """Encapsulate lifecycle declarations and next-action resolution."""

    def __init__(self, skills: tuple[SkillMetadata, ...]) -> None:
        self._skills = skills

    @classmethod
    async def load(cls, root: Path) -> Lifecycle:
        return cls(await load_lifecycle_skills(root))

    async def next_action(
        self, record: SpecRecord, selected_name: str | None
    ) -> str | None:
        """Return the next owning workflow action for one listed durable record."""
        current, _ = await record.status()
        if current is None:
            return None
        raw_kind = current.get("kind")
        raw_status = current.get("status")
        if not isinstance(raw_kind, str) or not isinstance(raw_status, str):
            return None
        kind = ChangeKind.from_string(raw_kind)
        status = ChangeStatus.from_string(raw_status)
        if kind is None or status is None:
            return None
        if not kind.is_workflow_kind() or (
            status == ChangeStatus.PAUSED and kind != ChangeKind.SPIKE
        ):
            return None
        if kind.is_sidecar() and status in {ChangeStatus.DEFINED, ChangeStatus.PLANNED}:
            return ManagedSkill.ACTIVATE
        if status == ChangeStatus.BUILDING and (
            kind.is_sidecar() or kind == ChangeKind.CHANGE
        ):
            _, unfinished = await record.task_plan()
            return ManagedSkill.VERIFY if unfinished == 0 else ManagedSkill.BUILD
        if (
            kind == ChangeKind.CHANGE
            and record.name == selected_name
            and status.is_preparation()
        ):
            if status == ChangeStatus.PLANNED:
                _, unfinished = await record.task_plan()
                if unfinished == 0:
                    return ManagedSkill.VERIFY
            _, size = await record.estimate_size()
            if size is None:
                return ManagedSkill.ESTIMATE
            if (
                size != "S"
                and (await record.artifact("design.md")).state != "available"
            ):
                return ManagedSkill.DESIGN
            if (await record.artifact("tasks.md")).state not in {"available", "empty"}:
                return ManagedSkill.TASKS
            return ManagedSkill.BUILD
        if (
            kind == ChangeKind.CHANGE
            and record.name != selected_name
            and status.is_preparation()
        ):
            return ManagedSkill.ACTIVATE
        if status == ChangeStatus.DEFINED:
            return ManagedSkill.ACTIVATE
        skills = self._skills
        candidates = [
            transition
            for skill in skills
            if skill.lifecycle is not None
            for transition in skill.lifecycle.transitions
            if transition.target.status == status
            and transition.target.kind in {None, kind}
            and transition.source.kind in {None, kind}
            and transition.next_skill is not None
        ]
        exact = [t for t in candidates if t.target.kind == kind]
        if exact:
            candidates = exact
        same_state = [t for t in candidates if t.source.status == status]
        if same_state:
            candidates = same_state
        actions = {t.next_skill for t in candidates}
        return next(iter(actions)) if len(actions) == 1 else None


async def load_lifecycle_skills(target: Path) -> tuple[SkillMetadata, ...]:
    """Read the project's managed lifecycle declarations or packaged defaults."""
    installed = await read_installed_lifecycle(target / ".agents")
    with as_file(await packaged_distribution_root()) as root:
        inventory = await scan_managed_inventory(root, packaged=True)
    declarations = {skill.metadata.name: skill.metadata for skill in inventory.skills}
    declarations.update({skill.name: skill for skill in installed})
    return tuple(declarations.values())


async def _reciprocal_relationship_count(sidecar: SpecRecord, parent_name: str) -> int:
    relationships = ((await sidecar.status())[0] or {}).get("relationships")
    if not isinstance(relationships, list):
        return 0
    return sum(
        isinstance(relationship, dict)
        and relationship.get("change") == parent_name
        and relationship.get("type") == "origin"
        and relationship.get("delivery") == CONCURRENT_DELIVERY
        for relationship in relationships
    )


def _sidecar_diagnostic(
    parent: SpecRecord, code: str, detail: str
) -> LifecycleDiagnostic:
    return LifecycleDiagnostic(
        code, f"{parent.directory / 'status.json'}: {code.replace('-', ' ')}: {detail}"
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
            record.directory / "status.json",
            _lifecycle_statuses_for_kind(
                skills, ((await record.status())[0] or {}).get("kind")
            ),
            diagnostics,
        )
        status = ((await record.status())[0] or {}).get("status")
        if record.archived and status not in terminal_statuses:
            diagnostics.append(
                LifecycleDiagnostic(
                    "archived-not-complete",
                    f"{record.directory / 'status.json'}: archived spec is not terminal",
                )
            )
        if not record.archived and status == ChangeStatus.CANCELLED:
            diagnostics.append(
                _diagnostic(
                    record.directory / "status.json",
                    "cancelled-not-archived",
                    "cancelled status",
                )
            )
    await _validate_concurrent_relationships(snapshot.state, diagnostics)
    return tuple(diagnostics)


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
            if ((await parent.status())[0] or {}).get("kind") != ChangeKind.CHANGE:
                continue
            relationships = ((await parent.status())[0] or {}).get("relationships")
            if not isinstance(relationships, list):
                continue
            for relationship in relationships:
                if not isinstance(relationship, dict):
                    continue
                if relationship.get("delivery") != CONCURRENT_DELIVERY:
                    continue
                name = relationship.get("change")
                relation_kind = relationship.get("type")
                if not isinstance(name, str) or relation_kind not in SIDECAR_KINDS:
                    diagnostics.append(
                        _sidecar_diagnostic(
                            parent, "invalid-sidecar-relationship", "relationship"
                        )
                    )
                    continue
                sidecar = by_name.get(name)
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
                parent = by_name.get(parent_name)
                if parent is not None:
                    try:
                        parent = await refresh_record(parent)
                    except ChangeStateError:
                        parent = None
                if (
                    parent is None
                    or ((await parent.status())[0] or {}).get("kind")
                    != ChangeKind.CHANGE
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
    state = await SpecRecord.snapshot(target_directory)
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
    kind = record.get("kind", ChangeKind.CHANGE)
    if not isinstance(kind, str):
        diagnostics.append(_diagnostic(path, "invalid-kind", "kind"))
    if not isinstance(status, str) or status not in statuses:
        diagnostics.append(_diagnostic(path, "invalid-status", "status"))
    if (
        status == ChangeStatus.VERIFIED
        and _nested_status(record, "verification") != "pass"
    ):
        diagnostics.append(_diagnostic(path, "missing-evidence", "verification"))
    review_status = _nested_status(record, "review")
    if status == ChangeStatus.APPROVED and review_status == "resolved":
        if not await _has_settled_resolved_review(path.parent / "review-findings.json"):
            diagnostics.append(_diagnostic(path, "missing-evidence", "review"))
    elif (
        status == ChangeStatus.APPROVED
        and review_status != "pass"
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
        and dispatch.get("state") == "complete"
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
