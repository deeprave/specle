"""Skill inventory metadata and installation support."""

from __future__ import annotations

import json
import re
import uuid
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable, Iterable
from contextlib import suppress
from dataclasses import dataclass, replace
from importlib.resources import as_file, files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import NotRequired, TypedDict

import anyio
from packaging.version import InvalidVersion, Version
from strictyaml import Any as YamlAny
from strictyaml import Bool, Enum, Int, Map, MapCombined, Optional, Seq, Str, load
from strictyaml.exceptions import StrictYAMLError

from specle.bootstrap import (
    bootstrap,
    has_claude,
    link_claude_skills,
    normalise_shared_onboarding_example,
    retired_claude_skill_links,
)
from specle.file_reading import read_regular_bytes, read_regular_text
from specle.file_writing import replace_text, update_locked_text
from specle.migration_v1 import V1_OBSOLETE_IGNORE_RULES
from specle.paths import CollectionName, SpeclePaths
from specle.schema_registry import SCHEMA_IDENTIFIERS
from specle.state_enums import ChangeKind, ChangeStatus, ManagedSkill
from specle.update_models import (
    UpdateAction,
    UpdatePlan,
)

_SKILL_NAME = re.compile(r"[a-z][a-z0-9-]*")


def _user_owned_skill_resource(skill: str, path: Path) -> bool:
    """Identify packaged review configuration and prompts owned by their user."""
    if skill != ManagedSkill.INDIE_REVIEW:
        return False
    return path == Path("agents/review-agents.yaml") or (
        path.parent == Path("resources")
        and path.name.startswith("reviewer-")
        and path.suffix == ".md"
    )


async def indie_review_resources(root: Path) -> tuple[Path, ...]:
    """Find supplied review resources relative to a distribution."""
    skill = anyio.Path(root) / "skills" / ManagedSkill.INDIE_REVIEW
    if not await skill.is_dir():
        return ()
    paths = [
        Path("skills") / ManagedSkill.INDIE_REVIEW / path.relative_to(skill)
        async for path in skill.rglob("*")
        if await path.is_file()
        and (
            _user_owned_skill_resource(
                ManagedSkill.INDIE_REVIEW, Path(path.relative_to(skill))
            )
            or path.relative_to(skill) == Path("resources/review-schema.json")
        )
    ]
    return tuple(sorted(paths))


_UPDATE_SKILL_FRONTMATTER_SCHEMA = MapCombined(
    {
        "name": Str(),
        "specle_managed": Bool(),
        Optional("specle_version"): Str(),
    },
    Str(),
    YamlAny(),
)
_WORKFLOW_REFERENCE = re.compile(
    r"\b(?:use|follow) the `([^`]+)` workflow\b", re.IGNORECASE
)
_WORKFLOW_FRONTMATTER_SCHEMA = Map(
    {
        "name": Str(),
        "description": Str(),
        "usage": Str(),
        "specle_managed": Bool(),
        Optional("specle_version"): Str(),
    }
)
_LIFECYCLE_STATUSES = tuple(str(value) for value in ChangeStatus)
_LIFECYCLE_KINDS = tuple(str(value) for value in ChangeKind if value.is_workflow_kind())
_LIFECYCLE_STATE_SCHEMA = Str() | Map(
    {
        "status": Enum(_LIFECYCLE_STATUSES),
        Optional("kind"): Enum(_LIFECYCLE_KINDS),
    }
)
_SKILL_FRONTMATTER_SCHEMA = Map(
    {
        "name": Str(),
        Optional("specle_managed"): Bool(),
        Optional("specle_version"): Str(),
        "specle_group": Str(),
        "description": Str(),
        "usage": Str(),
        Optional("requires"): Seq(Str()),
        Optional("lifecycle"): Map(
            {
                Optional("accepts"): Seq(Enum(_LIFECYCLE_STATUSES)),
                Optional("creates"): Seq(Enum(_LIFECYCLE_STATUSES)),
                Optional("transitions"): Seq(
                    Map(
                        {
                            "from": _LIFECYCLE_STATE_SCHEMA,
                            "to": _LIFECYCLE_STATE_SCHEMA,
                            Optional("next"): Str(),
                        }
                    )
                ),
                Optional("terminal"): Seq(Enum(_LIFECYCLE_STATUSES)),
                Optional("routes"): Seq(
                    Map(
                        {
                            "statuses": Seq(Enum(_LIFECYCLE_STATUSES)),
                            "kinds": Seq(Enum(_LIFECYCLE_KINDS)),
                            "when": Seq(
                                Enum(
                                    (
                                        "always",
                                        "selected",
                                        "unselected",
                                        "estimate-missing",
                                        "estimate-present",
                                        "design-needed",
                                        "design-ready",
                                        "tasks-missing",
                                        "tasks-present",
                                        "tasks-complete",
                                        "tasks-incomplete",
                                        "verification-handoff",
                                        "review-actions-pending",
                                        "review-actions-blocked",
                                    )
                                )
                            ),
                            "priority": Int(),
                            Optional("blocked"): Bool(),
                        }
                    )
                ),
            }
        ),
    }
)
_GROUP_ORDER = (
    "Reference",
    "Setup",
    "Coordination",
    "Discovery",
    "Planning",
    "Implementation",
    "Quality",
    "Integration",
    "Alternatives",
    "Reporting",
)


class SkillMetadataError(ValueError):
    """Raised when a skill's required metadata is invalid."""


class SkillInstallationError(ValueError):
    """Raised when a skill cannot be safely installed."""


@dataclass(frozen=True, slots=True)
class SkillMetadata:
    """The Specle grouping and direct dependencies declared by a skill."""

    name: str
    specle_group: str
    description: str
    usage: str
    requires: tuple[str, ...]
    path: Path
    lifecycle: LifecycleDeclaration | None = None
    specle_version: str | None = None


@dataclass(frozen=True, slots=True)
class ResourceVersion:
    """One managed document identified by its path and declared version."""

    path: Path
    version: str | None


@dataclass(frozen=True, slots=True)
class ManagedSkillInventory:
    """One scanned managed skill with its parsed metadata and document version."""

    metadata: SkillMetadata
    resources: tuple[ResourceVersion, ...]
    update_repair: bool = False


@dataclass(frozen=True, slots=True)
class DistributionInventory:
    """A scanned distribution root with managed skills and shared resources."""

    root: Path
    skills: tuple[ManagedSkillInventory, ...]
    resources: tuple[ResourceVersion, ...]
    unmanaged_skill_files: tuple[Path, ...]
    unmanaged_resources: tuple[Path, ...]
    lifecycle: LifecycleAnalysis
    package_diagnostics: tuple[str, ...]
    unknown_encoding_resources: tuple[Path, ...] = ()


@dataclass(frozen=True, slots=True)
class LifecycleTransition:
    """One declared lifecycle edge owned by a skill."""

    source: LifecycleState
    target: LifecycleState
    next_skill: ManagedSkill | None


@dataclass(frozen=True, slots=True)
class LifecycleState:
    """A lifecycle status with an optional kind constraint."""

    status: str
    kind: str | None = None


@dataclass(frozen=True, slots=True)
class LifecycleRoute:
    """One declarative routing condition owned by a managed skill."""

    statuses: tuple[str, ...]
    kinds: tuple[str, ...]
    conditions: tuple[str, ...]
    priority: int
    blocked: bool = False


@dataclass(frozen=True, slots=True)
class LifecycleDeclaration:
    """The constrained lifecycle metadata a skill exposes to agents and validation."""

    accepts: tuple[str, ...]
    creates: tuple[str, ...]
    transitions: tuple[LifecycleTransition, ...]
    terminal: tuple[str, ...]
    routes: tuple[LifecycleRoute, ...] = ()


@dataclass(frozen=True, slots=True)
class LifecycleDiagnostic:
    """One lifecycle-contract inconsistency found during inventory inspection."""

    code: str
    message: str


@dataclass(frozen=True, slots=True)
class LifecycleAnalysis:
    """The reusable lifecycle graph derived from one managed inventory."""

    statuses: frozenset[str]
    created: frozenset[str]
    terminal: frozenset[str]
    edges: tuple[tuple[str, str], ...]
    diagnostics: tuple[LifecycleDiagnostic, ...]


class SkillIndexEntry(TypedDict):
    """A skill entry in the generated installed-skill index."""

    name: str
    description: str
    usage: str


class SkillIndexGroup(TypedDict):
    """A named group in the generated installed-skill index."""

    name: str
    skills: list[SkillIndexEntry]


SkillIndex = TypedDict(
    "SkillIndex",
    {"$schema": str, "groups": list[SkillIndexGroup]},
)


class SkillFrontmatter(TypedDict):
    """Schema-validated frontmatter fields for a package-owned skill."""

    name: str
    specle_group: str
    description: str
    usage: str
    specle_version: NotRequired[str]
    requires: NotRequired[list[str]]
    lifecycle: NotRequired[dict[str, object]]


async def packaged_distribution_root() -> Traversable:
    """Return the packaged root containing skills and package policy."""
    root = files("specle").joinpath("blueprints")
    with as_file(root) as root_path:
        path = anyio.Path(root_path)
        if (
            not await (path / "skills").is_dir()
            or not await (path / "policies").is_dir()
        ):
            raise SkillMetadataError("the packaged Specle distribution is unavailable")
    return root


def _read_skill_metadata(path: Path, contents: str) -> SkillMetadata:
    """Parse one buffered skill file into validated metadata."""
    values = _read_skill_frontmatter(path, contents)

    name = values["name"]
    specle_group = values["specle_group"]
    description = values["description"]
    usage = values["usage"]
    if not _SKILL_NAME.fullmatch(name):
        raise SkillMetadataError(f"{path} has an invalid skill name")

    return SkillMetadata(
        name=ManagedSkill.from_string(name) or name,
        specle_group=specle_group,
        description=description,
        usage=usage,
        requires=_parse_requires(values.get("requires", []), path),
        lifecycle=_parse_lifecycle(values.get("lifecycle"), path),
        specle_version=_parse_version(values.get("specle_version"), path),
        path=path,
    )


def _read_update_skill_metadata(path: Path, contents: str) -> SkillMetadata:
    """Read installed identity and version without interpreting older metadata."""
    try:
        values = load(
            _frontmatter_text(path, contents), _UPDATE_SKILL_FRONTMATTER_SCHEMA
        ).data
    except StrictYAMLError as error:
        detail = getattr(error, "problem", str(error).splitlines()[0])
        raise SkillMetadataError(f"{path} has invalid frontmatter: {detail}") from error
    name = values["name"]
    if not name.strip():
        raise SkillMetadataError(f"{path} has an invalid skill name")

    def text_value(key: str, default: str) -> str:
        value = values.get(key)
        return value if isinstance(value, str) else default

    return SkillMetadata(
        name=ManagedSkill.from_string(name) or name,
        specle_group=text_value("specle_group", "Unknown"),
        description=text_value("description", ""),
        usage=text_value("usage", ""),
        requires=(),
        path=path,
        specle_version=_parse_version(values.get("specle_version"), path),
    )


def build_skill_index(skills: tuple[SkillMetadata, ...]) -> SkillIndex:
    """Build the generated installed-skill index from validated metadata."""
    grouped: dict[str, list[SkillMetadata]] = {}
    for skill in skills:
        if skill.specle_group:
            grouped.setdefault(skill.specle_group, []).append(skill)

    order = {group: index for index, group in enumerate(_GROUP_ORDER)}
    groups: list[SkillIndexGroup] = []
    for group_name in sorted(
        grouped, key=lambda name: (order.get(name, len(order)), name)
    ):
        entries: list[SkillIndexEntry] = [
            {
                "name": skill.name,
                "description": skill.description,
                "usage": skill.usage,
            }
            for skill in sorted(grouped[group_name], key=lambda skill: skill.name)
        ]
        groups.append({"name": group_name, "skills": entries})
    return {"$schema": SCHEMA_IDENTIFIERS["skill-index"], "groups": groups}


def analyse_lifecycle(skills: tuple[SkillMetadata, ...]) -> LifecycleAnalysis:
    """Derive the lifecycle graph and all contract diagnostics from one inventory."""
    names = {skill.name for skill in skills}
    owners = tuple(skill for skill in skills if skill.lifecycle is not None)
    diagnostics: list[LifecycleDiagnostic] = []
    statuses: set[str] = set()
    created: set[str] = set()
    terminal: set[str] = set()
    edges: dict[str, set[str]] = defaultdict(set)
    terminal_edges: dict[str, set[tuple[str, str]]] = defaultdict(set)
    next_by_edge: dict[tuple[LifecycleState, LifecycleState], set[str | None]] = (
        defaultdict(set)
    )

    for skill in owners:
        assert skill.lifecycle is not None
        terminal.update(skill.lifecycle.terminal)

    for skill in owners:
        declaration = skill.lifecycle
        assert declaration is not None
        statuses.update(declaration.accepts)
        statuses.update(declaration.creates)
        statuses.update(declaration.terminal)
        created.update(declaration.creates)

        for transition in declaration.transitions:
            source = transition.source.status
            target = transition.target.status
            statuses.update((source, target))
            edges[source].add(target)
            terminal_edges[source].add((skill.name, target))
            next_by_edge[transition.source, transition.target].add(
                transition.next_skill
            )
            if source not in declaration.accepts:
                diagnostics.append(
                    LifecycleDiagnostic(
                        "unaccepted-transition-source",
                        f"{skill.path}: transition from '{source}' is not declared in accepts",
                    )
                )
            if transition.next_skill is not None and transition.next_skill not in names:
                diagnostics.append(
                    LifecycleDiagnostic(
                        "missing-next-skill",
                        f"{skill.path}: transition from '{source}' names unavailable skill '{transition.next_skill}'",
                    )
                )
            if target in terminal and transition.next_skill is not None:
                diagnostics.append(
                    LifecycleDiagnostic(
                        "terminal-transition-has-next",
                        f"terminal transition to '{target}' must not name a next skill",
                    )
                )
            if target not in terminal and transition.next_skill is None:
                diagnostics.append(
                    LifecycleDiagnostic(
                        "non-terminal-transition-missing-next",
                        f"non-terminal transition to '{target}' must name a next skill",
                    )
                )

    if not terminal:
        diagnostics.append(
            LifecycleDiagnostic(
                "missing-terminal", "no terminal lifecycle status is declared"
            )
        )
    if not created:
        diagnostics.append(
            LifecycleDiagnostic(
                "missing-created-status", "no lifecycle status is created"
            )
        )

    for (source, target), next_skills in sorted(
        next_by_edge.items(), key=lambda entry: (entry[0][0].status, entry[0][1].status)
    ):
        if len(next_skills) > 1:
            diagnostics.append(
                LifecycleDiagnostic(
                    "contradictory-transition",
                    "transitions from "
                    f"'{source.status}' to '{target.status}' name conflicting next skills",
                )
            )

    for status in sorted(terminal):
        # Cancellation remains available and triage can reopen an unfinished delivery.
        # Record selection and triage enforce archive and delivery-state guards.
        if any(
            not (target == "cancelled" and target in terminal)
            and not (status == "complete" and owner == "triage" and target == "triaged")
            for owner, target in terminal_edges.get(status, ())
        ):
            diagnostics.append(
                LifecycleDiagnostic(
                    "terminal-has-outgoing-transition",
                    f"terminal status '{status}' has an outgoing transition",
                )
            )

    reachable = _reachable_statuses(created, edges)
    for status in sorted(statuses - reachable):
        diagnostics.append(
            LifecycleDiagnostic(
                "unreachable-status",
                f"lifecycle status '{status}' cannot be reached from a created status",
            )
        )

    for status in sorted(statuses - terminal):
        if not edges.get(status):
            diagnostics.append(
                LifecycleDiagnostic(
                    "dead-end-status",
                    f"non-terminal lifecycle status '{status}' has no outgoing transition",
                )
            )
        elif not _can_reach_terminal(status, terminal, edges):
            diagnostics.append(
                LifecycleDiagnostic(
                    "no-terminal-path",
                    f"non-terminal lifecycle status '{status}' cannot reach a terminal status",
                )
            )

    return LifecycleAnalysis(
        frozenset(statuses),
        frozenset(created),
        frozenset(terminal),
        tuple(
            (source, target)
            for source in sorted(edges)
            for target in sorted(edges[source])
        ),
        tuple(diagnostics),
    )


async def read_installed_lifecycle(root: Path) -> tuple[SkillMetadata, ...]:
    """Read usable lifecycle declarations without validating unrelated inventory."""
    directory = anyio.Path(root) / "skills"
    if not await directory.is_dir():
        return ()
    result: list[SkillMetadata] = []
    try:
        async for entry in directory.iterdir():
            skill_file = entry / "SKILL.md"
            try:
                contents = await read_regular_text(skill_file)
                if not _has_specle_managed_text(contents):
                    continue
                metadata = _read_skill_metadata(Path(skill_file), contents)
                if metadata.name == entry.name and metadata.lifecycle is not None:
                    result.append(metadata)
            except (OSError, UnicodeDecodeError, SkillMetadataError):
                continue
    except OSError:
        return ()
    return tuple(result)


async def scan_managed_inventory(
    distribution_root: Path,
    *,
    packaged: bool = False,
    validate_dependencies: bool = True,
    repair_workflows: bool = False,
    update_read: bool = False,
) -> DistributionInventory:
    """Asynchronously scan one blueprint or installed `.agents` root."""
    root = await anyio.Path(distribution_root).expanduser()
    root = await root.resolve()
    skills_root = root / "skills"
    if not await skills_root.is_dir():
        label = (
            "installed skill inventory" if root.name == ".agents" else "skill inventory"
        )
        raise SkillMetadataError(f"the {label} is unavailable at {skills_root}")
    skills: list[ManagedSkillInventory] = []
    names: set[str] = set()
    unmanaged: list[Path] = []
    workflow_references: list[tuple[Path, str]] = []
    directories = [path async for path in skills_root.iterdir() if await path.is_dir()]
    for directory in sorted(directories, key=lambda path: path.name):
        skill_file = directory / "SKILL.md"
        if not await skill_file.exists() and not await skill_file.is_symlink():
            continue
        try:
            contents = await read_regular_text(skill_file)
        except (FileNotFoundError, OSError) as error:
            raise SkillMetadataError(f"unable to read {skill_file}: {error}") from error
        if not _has_specle_managed_text(contents):
            unmanaged.append(Path(skill_file))
            continue
        workflow_references.extend(
            (Path(skill_file), name) for name in _WORKFLOW_REFERENCE.findall(contents)
        )
        update_repair = False
        try:
            metadata = _read_skill_metadata(Path(skill_file), contents)
        except SkillMetadataError:
            if not update_read:
                raise
            metadata = _read_update_skill_metadata(Path(skill_file), contents)
            update_repair = True
        if metadata.name != directory.name:
            raise SkillMetadataError(f"{skill_file} does not match its directory name")
        if metadata.name in names:
            raise SkillMetadataError(
                f"{skill_file} duplicates managed skill '{metadata.name}'"
            )
        names.add(metadata.name)
        skills.append(
            ManagedSkillInventory(
                metadata,
                (
                    ResourceVersion(
                        Path("skills") / metadata.name / "SKILL.md",
                        metadata.specle_version,
                    ),
                ),
                update_repair,
            )
        )
    metadata = tuple(record.metadata for record in skills)
    if validate_dependencies:
        _validate_skill_dependencies(metadata)
    policy_resources, unmanaged_resources = await _scan_managed_policies(root)
    (
        workflow_resources,
        unmanaged_workflows,
        nested_references,
        unknown_encoding_resources,
    ) = await _scan_managed_workflows(root, repair=repair_workflows and not packaged)
    workflow_references.extend(nested_references)
    if validate_dependencies and workflow_references:
        workflow_names = {resource.path.stem for resource in workflow_resources}
        for caller_path, name in workflow_references:
            if _SKILL_NAME.fullmatch(name) is None:
                raise SkillMetadataError(
                    f"{caller_path} references an invalid workflow name '{name}'"
                )
            if name not in workflow_names:
                expected = Path(root / "workflows" / f"{name}.md")
                raise SkillMetadataError(
                    f"{caller_path} references workflow '{name}', expected at {expected}"
                )
        if not any(
            resource.path == Path("policies/workflows.md")
            for resource in policy_resources
        ):
            raise SkillMetadataError(
                f"managed workflow references require {root / 'policies' / 'workflows.md'}"
            )
    root_path = Path(root)
    diagnostics = _package_completeness_diagnostics(
        root_path, tuple(skills), policy_resources
    )
    if packaged:
        diagnostics += await packaged_skill_diagnostics(names)
        diagnostics += tuple(
            f"packaged managed document has a missing or invalid specle_version: {resource.path}"
            for resource in (
                *(resource for skill in skills for resource in skill.resources),
                *policy_resources,
                *workflow_resources,
            )
            if resource.version is None
        )
    return DistributionInventory(
        root_path,
        tuple(skills),
        (*policy_resources, *workflow_resources),
        tuple(unmanaged),
        (*unmanaged_resources, *unmanaged_workflows),
        analyse_lifecycle(metadata),
        diagnostics,
        unknown_encoding_resources,
    )


async def packaged_skill_diagnostics(names: set[str]) -> tuple[str, ...]:
    """Report mismatches in the packaged inventory without affecting user skills."""
    expected = {str(skill) for skill in ManagedSkill}
    return tuple(
        [f"packaged managed skill missing: {name}" for name in sorted(expected - names)]
        + [
            f"unexpected packaged managed skill: {name}"
            for name in sorted(names - expected)
        ]
    )


def _package_completeness_diagnostics(
    root: Path,
    skills: tuple[ManagedSkillInventory, ...],
    resources: tuple[ResourceVersion, ...],
) -> tuple[str, ...]:
    """Derive package completeness diagnostics during inventory inspection."""
    diagnostics: list[str] = []
    if not skills:
        diagnostics.append("the packaged managed skill inventory is empty")
    elif not any(record.metadata.name == ManagedSkill.SPECLE for record in skills):
        diagnostics.append("the packaged skill inventory has no 'specle' skill")
    if not resources:
        diagnostics.append(f"the policy inventory is empty at {root / 'policies'}")
    return tuple(diagnostics)


def compare_managed_inventories(
    blueprint: DistributionInventory, installed: DistributionInventory
) -> tuple[str, ...]:
    """Report managed skill and resource drift between scanned inventories."""
    diagnostics: list[str] = []
    expected_skills = {record.metadata.name: record for record in blueprint.skills}
    installed_skills = {record.metadata.name: record for record in installed.skills}
    for name in sorted(expected_skills.keys() - installed_skills.keys()):
        diagnostics.append(f"missing managed skill (requires update): {name}")
    for name in sorted(installed_skills.keys() - expected_skills.keys()):
        diagnostics.append(f"unexpected managed skill (requires update): {name}")
    for name in sorted(expected_skills.keys() & installed_skills.keys()):
        diagnostics.extend(
            _compare_resources(
                expected_skills[name].resources,
                installed_skills[name].resources,
                "managed",
            )
        )
    diagnostics.extend(
        _compare_resources(blueprint.resources, installed.resources, "managed")
    )
    return tuple(sorted(diagnostics))


def _check_workflow_ownership(
    root: Path, unknown: tuple[Path, ...], candidates: Iterable[Path]
) -> None:
    for candidate in candidates:
        if candidate in unknown:
            raise SkillInstallationError(
                f"{root / candidate}: ownership cannot be established "
                "because the file is not valid UTF-8"
            )


async def build_update_plan(
    blueprint: DistributionInventory,
    installed: DistributionInventory,
    target_directory: Path,
    *,
    force: bool = False,
) -> UpdatePlan:
    """Build the update plan for the scanned inventories."""
    from specle.update import build_update_plan as plan_update

    plan = await plan_update(blueprint, installed, target_directory)
    if force:
        destinations = [
            *(Path("skills") / skill.metadata.name for skill in blueprint.skills),
            *(resource.path for resource in blueprint.resources),
        ]
        agents_root = anyio.Path(installed.root)
        actions = [
            UpdateAction(
                "replace" if await (agents_root / path).exists() else "add", path
            )
            for path in destinations
        ]
        actions.extend(action for action in plan.actions if action.action == "remove")
        plan = replace(plan, actions=tuple(actions))
    _check_workflow_ownership(
        installed.root,
        installed.unknown_encoding_resources,
        (a.path for a in plan.actions),
    )
    projected = (
        tuple(record.metadata for record in blueprint.skills)
        if force
        else tuple(
            _projected_skill_metadata(blueprint, installed, list(plan.actions)).values()
        )
    )
    _validate_skill_dependencies(projected)
    if not blueprint.lifecycle.diagnostics:
        lifecycle = analyse_lifecycle(projected)
        if lifecycle.diagnostics:
            raise SkillInstallationError(lifecycle.diagnostics[0].message)
    return plan


async def update_distribution(
    source_root: Path,
    target_directory: Path,
    blueprint: DistributionInventory,
    installed: DistributionInventory,
    *,
    plan: UpdatePlan | None = None,
    force: bool = False,
    dry_run: bool = False,
    approve_conflicts: bool = False,
    preserve_migration: bool = False,
) -> UpdatePlan:
    """Asynchronously update a valid target using scanned document versions."""
    target = await anyio.Path(target_directory).expanduser()
    target = await target.resolve()
    source = await anyio.Path(source_root).expanduser()
    source = await source.resolve()
    if not await target.is_dir():
        raise SkillInstallationError(
            f"target directory must be an existing directory: {target}"
        )
    if Path(installed.root) != Path(target / ".agents"):
        expected_skills = {skill.metadata.name for skill in blueprint.skills}
        expected_resources = {resource.path for resource in blueprint.resources}
        conflicts = [
            skill_file
            for skill_file in installed.unmanaged_skill_files
            if skill_file.parent.name in expected_skills
        ]
        conflicts.extend(
            installed.root / resource
            for resource in installed.unmanaged_resources
            if resource in expected_resources
        )
        if conflicts:
            raise SkillInstallationError(
                "user-owned guidance conflicts with shared update: "
                + ", ".join(str(path) for path in conflicts)
            )
    if plan is None:
        plan = await build_update_plan(blueprint, installed, Path(target), force=force)
    _check_workflow_ownership(
        installed.root,
        installed.unknown_encoding_resources,
        (a.path for a in plan.actions),
    )
    if dry_run:
        return plan
    if force:
        await initialise_distribution(
            Path(source),
            Path(target),
            force=True,
            preserve_migration=preserve_migration,
            managed_agents_root=installed.root,
            protect_unmanaged=Path(installed.root) != Path(target / ".agents"),
        )
        return plan
    conflicts = tuple(
        action
        for action in plan.actions
        if action.force_only or (action.requires_confirmation and not approve_conflicts)
    )
    if conflicts:
        return replace(plan, declined=conflicts)
    approved = list(plan.actions)
    if not approved:
        try:
            await _update_runtime_ignores(target)
            await _ensure_runtime_collections(target)
            await normalise_shared_onboarding_example(Path(target))
            if anyio.Path(installed.root) == target / ".agents":
                await link_claude_skills(
                    Path(target), _claude_skill_names(installed, preserve_migration)
                )
        except OSError as error:
            raise SkillInstallationError(
                "unable to create Claude skill links"
            ) from error
        return replace(plan)
    index_skills = _projected_skill_metadata(blueprint, installed, approved)
    agents_root = anyio.Path(installed.root)
    retired_names = tuple(
        action.path.parts[1]
        for action in approved
        if action.action == "remove"
        and len(action.path.parts) == 2
        and action.path.parts[0] == "skills"
    )
    retired_links = (
        await retired_claude_skill_links(Path(target), retired_names)
        if agents_root == target / ".agents"
        else ()
    )
    staged: list[tuple[anyio.Path, anyio.Path]] = []
    temporary_paths: list[anyio.Path] = []
    removals: list[anyio.Path] = []
    staging_directories: list[anyio.Path] = []
    try:
        for action in approved:
            destination = agents_root / action.path
            if (
                action.path.parts[0] == "skills"
                and len(action.path.parts) == 2
                and action.action != "remove"
            ):
                await _stage_skill_tree(
                    source / action.path,
                    destination,
                    agents_root,
                    staged,
                    temporary_paths,
                    staging_directories,
                )
            elif action.action in {"add", "upgrade"}:
                temporary = _temporary_sibling(destination)
                temporary_paths.append(temporary)
                staging_directories.extend(
                    await _missing_parent_directories(temporary.parent, agents_root)
                )
                await _copy_file(source / action.path, temporary)
                staged.append((temporary, destination))
            elif action.action == "remove":
                removals.append(
                    destination / "SKILL.md"
                    if action.path.parts[0] == "skills"
                    else destination
                )
    except (OSError, TypeError, ValueError) as error:
        await _clean_up_paths(temporary_paths)
        await _remove_empty_directories(staging_directories)
        raise SkillInstallationError("unable to stage the Specle update") from error
    except BaseException:
        with anyio.CancelScope(shield=True):
            await _clean_up_paths(temporary_paths)
            await _remove_empty_directories(staging_directories)
        raise
    index_destination = agents_root / "skills" / ManagedSkill.SPECLE / "index.json"
    removals.append(index_destination)

    async def generate_index() -> None:
        await index_destination.parent.mkdir(parents=True, exist_ok=True)
        await replace_text(
            index_destination,
            json.dumps(
                build_skill_index(
                    tuple(index_skills[name] for name in sorted(index_skills))
                ),
                indent=2,
            )
            + "\n",
        )

    with anyio.CancelScope(shield=True):
        await _apply_staged_changes(
            staged,
            [*removals, *retired_links],
            after_apply=generate_index,
            cleanup_directories=staging_directories,
        )
        await _remove_empty_parents(removals, agents_root)
    try:
        await _update_runtime_ignores(target)
        await _ensure_runtime_collections(target)
        await normalise_shared_onboarding_example(Path(target))
        current = await scan_managed_inventory(
            Path(agents_root), validate_dependencies=False
        )
        if agents_root == target / ".agents":
            await link_claude_skills(
                Path(target), _claude_skill_names(current, preserve_migration)
            )
    except OSError as error:
        raise SkillInstallationError("unable to create Claude skill links") from error
    return replace(plan)


def _claude_skill_names(
    inventory: DistributionInventory, preserve_migration: bool
) -> tuple[str, ...]:
    return tuple(
        record.metadata.name
        for record in inventory.skills
        if not preserve_migration or record.metadata.name != "migrate-from-v1"
    )


def _projected_skill_metadata(
    blueprint: DistributionInventory,
    installed: DistributionInventory,
    approved: list[UpdateAction],
) -> dict[str, SkillMetadata]:
    """Return managed skill metadata for the post-update installed inventory."""
    result = {record.metadata.name: record.metadata for record in installed.skills}
    blueprint_skills = {
        record.metadata.name: record.metadata for record in blueprint.skills
    }
    for action in approved:
        parts = action.path.parts
        if len(parts) != 2 or parts[0] != "skills":
            continue
        name = parts[1]
        if action.action == "remove":
            result.pop(name, None)
        else:
            result[name] = blueprint_skills[name]
    return result


async def _scan_managed_policies(
    root: anyio.Path,
) -> tuple[tuple[ResourceVersion, ...], tuple[Path, ...]]:
    policies_root = root / "policies"
    if not await policies_root.is_dir():
        return (), ()
    resources: list[ResourceVersion] = []
    unmanaged: list[Path] = []
    paths = [path async for path in policies_root.glob("*.md")]
    for path in sorted(paths, key=lambda candidate: candidate.name):
        try:
            contents = await read_regular_text(path)
        except (FileNotFoundError, OSError) as error:
            raise SkillMetadataError(f"unable to read {path}: {error}") from error
        if not _has_specle_managed_text(contents):
            unmanaged.append(Path("policies") / path.name)
            continue
        match = re.search(
            r"(?m)^specle_version:[ \t]*(?:\"([^\"\n]*)\"|'([^'\n]*)'|([^\s\"']+))[ \t]*$",
            _frontmatter_text(Path(path), contents),
        )
        value = (
            next((group for group in match.groups() if group is not None), None)
            if match
            else None
        )
        try:
            version = _parse_version(value, Path(path))
        except SkillMetadataError:
            version = None
        resources.append(ResourceVersion(Path("policies") / path.name, version))
    return tuple(resources), tuple(unmanaged)


async def _scan_managed_workflows(
    root: anyio.Path,
    *,
    repair: bool = False,
) -> tuple[
    tuple[ResourceVersion, ...],
    tuple[Path, ...],
    tuple[tuple[Path, str], ...],
    tuple[Path, ...],
]:
    """Discover managed workflow documents without claiming user-owned files."""
    directory = root / "workflows"
    if not await directory.is_dir():
        return (), (), (), ()
    resources: list[ResourceVersion] = []
    unmanaged: list[Path] = []
    references: list[tuple[Path, str]] = []
    unknown_encoding: list[Path] = []
    paths = [path async for path in directory.glob("*.md")]
    for path in sorted(paths, key=lambda candidate: candidate.name):
        try:
            raw = await read_regular_bytes(path)
        except (FileNotFoundError, OSError) as error:
            raise SkillMetadataError(f"unable to read {path}: {error}") from error
        relative = Path("workflows") / path.name
        try:
            contents = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            if _has_specle_managed_text(raw.decode("utf-8", errors="replace")):
                raise SkillMetadataError(f"{path} is not valid UTF-8") from error
            unmanaged.append(relative)
            unknown_encoding.append(relative)
            continue
        if not _has_specle_managed_text(contents):
            unmanaged.append(relative)
            continue
        try:
            values = load(
                _frontmatter_text(Path(path), contents), _WORKFLOW_FRONTMATTER_SCHEMA
            ).data
            name = values["name"]
            if not _SKILL_NAME.fullmatch(name) or name != path.stem:
                raise SkillMetadataError(
                    f"{path} has a workflow name that does not match its filename"
                )
            if not values["description"].strip() or not values["usage"].strip():
                raise SkillMetadataError(
                    f"{path} requires a workflow description and usage"
                )
            version = _parse_version(values.get("specle_version"), Path(path))
        except (StrictYAMLError, SkillMetadataError) as error:
            if repair:
                resources.append(ResourceVersion(relative, None))
                continue
            if isinstance(error, SkillMetadataError):
                raise
            raise SkillMetadataError(
                f"{path} has invalid workflow frontmatter"
            ) from error
        references.extend(
            (Path(path), name) for name in _WORKFLOW_REFERENCE.findall(contents)
        )
        resources.append(ResourceVersion(relative, version))
    return (
        tuple(resources),
        tuple(unmanaged),
        tuple(references),
        tuple(unknown_encoding),
    )


def _compare_resources(
    expected: tuple[ResourceVersion, ...],
    actual: tuple[ResourceVersion, ...],
    subject: str,
) -> tuple[str, ...]:
    """Compare managed document versions by relative path."""
    expected_by_path = {resource.path: resource for resource in expected}
    actual_by_path = {resource.path: resource for resource in actual}
    diagnostics: list[str] = []
    for path in sorted(expected_by_path.keys() - actual_by_path.keys()):
        diagnostics.append(f"missing {subject} resource (requires update): {path}")
    for path in sorted(actual_by_path.keys() - expected_by_path.keys()):
        diagnostics.append(f"unexpected {subject} resource (requires update): {path}")
    for path in sorted(expected_by_path.keys() & actual_by_path.keys()):
        expected_version = expected_by_path[path].version
        actual_version = actual_by_path[path].version
        if (
            actual_version is None
            or expected_version is None
            or Version(actual_version) < Version(expected_version)
        ):
            diagnostics.append(
                f"version drift in {subject} resource (requires update): {path}"
            )
        elif Version(actual_version) > Version(expected_version):
            diagnostics.append(
                f"version drift in {subject} resource (installed version is newer): {path}"
            )
    return tuple(diagnostics)


def _reachable_statuses(created: set[str], edges: dict[str, set[str]]) -> set[str]:
    """Return statuses reachable from any declared creation point."""
    reachable = set(created)
    pending = deque(created)
    while pending:
        source = pending.popleft()
        for target in edges.get(source, ()):
            if target not in reachable:
                reachable.add(target)
                pending.append(target)
    return reachable


def _can_reach_terminal(
    start: str, terminal: set[str], edges: dict[str, set[str]]
) -> bool:
    """Return whether a status has any directed path to a terminal state."""
    seen = {start}
    pending = deque([start])
    while pending:
        source = pending.popleft()
        for target in edges.get(source, ()):
            if target in terminal:
                return True
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return False


async def initialise_distribution(
    source_root: Path,
    target_directory: Path,
    *,
    force: bool = False,
    packaged: bool = False,
    preserve_migration: bool = False,
    managed_agents_root: Path | None = None,
    preflight_only: bool = False,
    protect_unmanaged: bool = False,
) -> tuple[Path, ...]:
    """Asynchronously install packaged skills and policy documents."""
    target = await anyio.Path(target_directory).expanduser()
    target = await target.resolve()
    if not await target.is_dir():
        raise SkillInstallationError(
            f"target directory must be an existing directory: {target}"
        )
    source = await anyio.Path(source_root).expanduser()
    source = await source.resolve()
    inventory = await scan_managed_inventory(Path(source), packaged=packaged)
    if inventory.package_diagnostics:
        raise SkillMetadataError(inventory.package_diagnostics[0])
    skills = tuple(record.metadata for record in inventory.skills)
    agents_root = (
        anyio.Path(managed_agents_root) if managed_agents_root else target / ".agents"
    )
    skills_root = agents_root / "skills"
    policies_root = agents_root / "policies"
    skill_destinations = [
        (source / "skills" / skill.name, skills_root / skill.name) for skill in skills
    ]
    policy_destinations = [
        (source / resource.path, agents_root / resource.path)
        for resource in inventory.resources
    ]
    if force:
        _, _, _, unknown_encoding = await _scan_managed_workflows(
            agents_root, repair=True
        )
        _check_workflow_ownership(
            Path(agents_root), unknown_encoding, (r.path for r in inventory.resources)
        )
    index_destination = skills_root / ManagedSkill.SPECLE / "index.json"
    destinations = [
        *(skills_root / skill.name for skill in skills),
        *(destination for _, destination in policy_destinations),
        index_destination,
    ]
    if protect_unmanaged:
        documents = [
            *(skills_root / skill.name / "SKILL.md" for skill in skills),
            *(destination for _, destination in policy_destinations),
        ]
        for document in documents:
            if not await document.exists() and not await document.is_symlink():
                continue
            try:
                existing = await read_regular_text(document)
            except (OSError, UnicodeError) as error:
                raise SkillInstallationError(
                    f"cannot establish ownership of {document}"
                ) from error
            if not _has_specle_managed_text(existing):
                raise SkillInstallationError(f"user-owned guidance exists: {document}")
    obsolete_skills = await _discover_obsolete_managed_skills(
        skills_root, {skill.name for skill in skills}
    )
    obsolete_policies = await _discover_obsolete_policies(
        policies_root,
        {
            resource.path.name
            for resource in inventory.resources
            if resource.path.parent == Path("policies")
        },
    )
    if preserve_migration:
        obsolete_skills = tuple(
            path for path in obsolete_skills if path.name != "migrate-from-v1"
        )
        obsolete_policies = tuple(
            path for path in obsolete_policies if path.name != "migration-from-v1.md"
        )
    obsolete_skill_names = tuple(path.name for path in obsolete_skills)
    obsolete_skills = tuple(path / "SKILL.md" for path in obsolete_skills)
    retired_links = (
        await retired_claude_skill_links(Path(target), obsolete_skill_names)
        if agents_root == target / ".agents"
        else ()
    )
    obsolete_workflows = await _discover_obsolete_policies(
        agents_root / "workflows",
        {
            resource.path.name
            for resource in inventory.resources
            if resource.path.parent == Path("workflows")
        },
    )
    collisions = [
        destination for destination in destinations if await destination.exists()
    ]
    collisions.extend((*obsolete_skills, *obsolete_policies, *obsolete_workflows))
    if collisions and not force:
        raise SkillInstallationError(
            "distribution-managed destination already exists: "
            + ", ".join(str(path) for path in collisions)
        )
    if preflight_only:
        return tuple(Path(path) for path in destinations)
    staged: list[tuple[anyio.Path, anyio.Path]] = []
    temporary_paths: list[anyio.Path] = []
    staging_directories: list[anyio.Path] = []
    try:
        await skills_root.mkdir(parents=True, exist_ok=True)
        await policies_root.mkdir(parents=True, exist_ok=True)
        for source_path, destination in skill_destinations:
            await _stage_skill_tree(
                source_path,
                destination,
                agents_root,
                staged,
                temporary_paths,
                staging_directories,
            )
        for source_path, destination in policy_destinations:
            temporary = _temporary_sibling(destination)
            temporary_paths.append(temporary)
            await _copy_file(source_path, temporary)
            staged.append((temporary, destination))
        index_temporary = _temporary_sibling(skills_root / "index.json")
        temporary_paths.append(index_temporary)
        await index_temporary.parent.mkdir(parents=True, exist_ok=True)
        await index_temporary.write_text(
            json.dumps(build_skill_index(skills), indent=2) + "\n"
        )
        staged.append((index_temporary, index_destination))
    except (OSError, TypeError, ValueError) as error:
        await _clean_up_paths(temporary_paths)
        await _remove_empty_directories(staging_directories)
        raise SkillInstallationError(
            "unable to stage the Specle distribution"
        ) from error
    except BaseException:
        with anyio.CancelScope(shield=True):
            await _clean_up_paths(temporary_paths)
            await _remove_empty_directories(staging_directories)
        raise
    with anyio.CancelScope(shield=True):
        await _apply_staged_changes(
            staged,
            [*obsolete_skills, *obsolete_policies, *obsolete_workflows, *retired_links],
            cleanup_directories=staging_directories,
        )
    try:
        if agents_root == target / ".agents":
            await _update_runtime_ignores(target)
            await _ensure_runtime_collections(target)
            await (target / ".agents").mkdir(parents=True, exist_ok=True)
            claude = await has_claude(Path(target))
            await bootstrap(Path(target), Path(source), claude=claude)
            await link_claude_skills(
                Path(target), tuple(skill.name for skill in skills)
            )
    except (OSError, UnicodeError, ValueError) as error:
        raise SkillInstallationError(
            f"unable to establish agent guidance or Claude skill links: {error}"
        ) from error
    return tuple(Path(path) for path in destinations)


def _parse_requires(value: list[str], path: Path) -> tuple[str, ...]:
    if any(not _SKILL_NAME.fullmatch(entry) for entry in value):
        raise SkillMetadataError(f"{path} has an invalid required skill name")
    return tuple(ManagedSkill.from_string(item) or item for item in value)


def _parse_lifecycle(value: object, path: Path) -> LifecycleDeclaration | None:
    """Convert schema-validated lifecycle metadata into typed declarations."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise SkillMetadataError(f"{path} has an invalid lifecycle value")

    def statuses(name: str) -> tuple[str, ...]:
        entries = value.get(name, [])
        if not isinstance(entries, list) or not all(
            isinstance(entry, str) for entry in entries
        ):
            raise SkillMetadataError(f"{path} has an invalid lifecycle {name}")
        result = []
        for entry in entries:
            status = ChangeStatus.from_string(entry)
            if status is None:
                raise SkillMetadataError(f"{path} has an unsupported lifecycle status")
            result.append(status)
        return tuple(result)

    transitions_value = value.get("transitions", [])
    if not isinstance(transitions_value, list):
        raise SkillMetadataError(f"{path} has invalid lifecycle transitions")
    transitions: list[LifecycleTransition] = []
    for entry in transitions_value:
        if not isinstance(entry, dict):
            raise SkillMetadataError(f"{path} has invalid lifecycle transitions")
        source = _parse_lifecycle_state(entry.get("from"), path)
        target = _parse_lifecycle_state(entry.get("to"), path)
        next_skill = entry.get("next")
        if next_skill is not None and not isinstance(next_skill, str):
            raise SkillMetadataError(f"{path} has invalid lifecycle transitions")
        if next_skill is not None:
            next_skill = ManagedSkill.from_string(next_skill)
            if next_skill is None:
                raise SkillMetadataError(f"{path} has an unsupported next skill")
        transitions.append(LifecycleTransition(source, target, next_skill))
    return LifecycleDeclaration(
        accepts=statuses("accepts"),
        creates=statuses("creates"),
        transitions=tuple(transitions),
        terminal=statuses("terminal"),
        routes=tuple(
            LifecycleRoute(
                tuple(route["statuses"]),
                tuple(route["kinds"]),
                tuple(route["when"]),
                route["priority"],
                route.get("blocked", False),
            )
            for route in value.get("routes", [])
        ),
    )


def _parse_lifecycle_state(value: object, path: Path) -> LifecycleState:
    """Normalise compact and nested lifecycle state declarations."""
    if isinstance(value, str):
        state = LifecycleState(value)
    elif not isinstance(value, dict):
        raise SkillMetadataError(f"{path} has invalid lifecycle transitions")
    else:
        status = value.get("status")
        kind = value.get("kind")
        if not isinstance(status, str) or (
            kind is not None and not isinstance(kind, str)
        ):
            raise SkillMetadataError(f"{path} has invalid lifecycle transitions")
        state = LifecycleState(status, kind)
    if ChangeStatus.from_string(state.status) is None:
        raise SkillMetadataError(f"{path} has an unsupported lifecycle status")
    if state.kind is not None:
        kind = ChangeKind.from_string(state.kind)
        if kind is None or not kind.is_workflow_kind():
            raise SkillMetadataError(f"{path} has an unsupported lifecycle kind")
    return replace(
        state,
        status=ChangeStatus.from_string(state.status) or state.status,
        kind=(ChangeKind.from_string(state.kind) or state.kind) if state.kind else None,
    )


def _validate_skill_dependencies(skills: tuple[SkillMetadata, ...]) -> None:
    """Ensure every declared direct dependency is present in the distribution."""
    names = {skill.name for skill in skills}
    for skill in skills:
        for requirement in skill.requires:
            if requirement not in names:
                raise SkillMetadataError(
                    f"{skill.path} requires missing skill '{requirement}'"
                )


async def _copy_file(source: anyio.Path, destination: anyio.Path) -> None:
    """Copy one file through AnyIO paths, creating its destination parent."""
    await destination.parent.mkdir(parents=True, exist_ok=True)
    await destination.write_bytes(await source.read_bytes())
    await destination.chmod((await source.stat()).st_mode & 0o7777)


def _temporary_sibling(destination: anyio.Path) -> anyio.Path:
    return destination.parent / f".specle-tmp-{destination.name}-{uuid.uuid4().hex}"


async def _copy_tree(source: anyio.Path, destination: anyio.Path) -> None:
    """Copy one directory tree through AnyIO paths."""
    await destination.mkdir(parents=True)
    async for child in source.iterdir():
        target = destination / child.name
        if await child.is_dir():
            await _copy_tree(child, target)
        else:
            await _copy_file(child, target)


async def _stage_skill_tree(
    source: anyio.Path,
    destination: anyio.Path,
    agents_root: anyio.Path,
    staged: list[tuple[anyio.Path, anyio.Path]],
    temporary_paths: list[anyio.Path],
    staging_directories: list[anyio.Path],
) -> None:
    """Stage managed files while leaving extra files in existing skills untouched."""
    if not await destination.is_dir():
        temporary = _temporary_sibling(destination)
        temporary_paths.append(temporary)
        staging_directories.extend(
            await _missing_parent_directories(temporary.parent, agents_root)
        )
        await temporary.parent.mkdir(parents=True, exist_ok=True)
        await _copy_tree(source, temporary)
        staged.append((temporary, destination))
        return
    files = [path async for path in source.rglob("*") if await path.is_file()]
    for path in sorted(files, key=str):
        relative = path.relative_to(source)
        target = destination / relative
        if _user_owned_skill_resource(source.name, Path(relative)) and (
            await target.exists() or await target.is_symlink()
        ):
            continue
        temporary = _temporary_sibling(target)
        temporary_paths.append(temporary)
        staging_directories.extend(
            await _missing_parent_directories(temporary.parent, agents_root)
        )
        await _copy_file(path, temporary)
        staged.append((temporary, target))


async def _remove_path(path: anyio.Path) -> None:
    """Remove a file or directory tree through AnyIO paths when present."""
    if await path.is_symlink():
        await path.unlink()
        return
    if not await path.exists():
        return
    if await path.is_dir():
        async for child in path.iterdir():
            await _remove_path(child)
        await path.rmdir()
    else:
        await path.unlink()


async def _clean_up_paths(paths: list[anyio.Path]) -> None:
    for path in paths:
        with suppress(OSError):
            await _remove_path(path)


async def _missing_parent_directories(
    directory: anyio.Path, root: anyio.Path
) -> list[anyio.Path]:
    missing: list[anyio.Path] = []
    while directory != root and not await directory.exists():
        missing.append(directory)
        directory = directory.parent
    return missing


async def _remove_empty_directories(directories: list[anyio.Path]) -> None:
    for directory in sorted(
        set(directories), key=lambda path: len(path.parts), reverse=True
    ):
        with suppress(OSError):
            await directory.rmdir()


async def _remove_empty_parents(removals: list[anyio.Path], root: anyio.Path) -> None:
    for removed in removals:
        parent = removed.parent
        while parent != root:
            try:
                await parent.rmdir()
            except OSError:
                break
            parent = parent.parent


async def _apply_staged_changes(
    staged: list[tuple[anyio.Path, anyio.Path]],
    removals: list[anyio.Path],
    *,
    after_apply: Callable[[], Awaitable[None]] | None = None,
    cleanup_directories: list[anyio.Path] | None = None,
) -> None:
    """Atomically replace staged destinations with recoverable backups."""
    backups: list[tuple[anyio.Path, anyio.Path]] = []
    created: list[anyio.Path] = []
    destination: anyio.Path | None = None
    try:
        for destination in removals:
            if await destination.exists() or await destination.is_symlink():
                backup = (
                    destination.parent
                    / f".specle-backup-{destination.name}-{uuid.uuid4().hex}"
                )
                await destination.replace(backup)
                backups.append((destination, backup))
        for temporary, destination in staged:
            await destination.parent.mkdir(parents=True, exist_ok=True)
            if await destination.exists():
                backup = (
                    destination.parent
                    / f".specle-backup-{destination.name}-{uuid.uuid4().hex}"
                )
                await destination.replace(backup)
                backups.append((destination, backup))
            else:
                created.append(destination)
            await temporary.replace(destination)
        if after_apply is not None:
            await after_apply()
    except OSError as error:
        failed_destination = destination
        await _clean_up_paths(created)
        await _remove_empty_directories(cleanup_directories or [])
        unrestored: list[anyio.Path] = []
        for destination, backup in reversed(backups):
            try:
                await _remove_path(destination)
                if await backup.exists() or await backup.is_symlink():
                    await backup.replace(destination)
            except OSError:
                if await backup.exists() or await backup.is_symlink():
                    unrestored.append(backup)
        await _clean_up_paths([temporary for temporary, _ in staged])
        recovery = ""
        if unrestored:
            recovery = "; retained recovery backup(s): " + ", ".join(
                str(backup) for backup in unrestored
            )
        raise SkillInstallationError(
            f"unable to replace managed destination: {failed_destination}{recovery}"
        ) from error
    await _clean_up_paths([backup for _, backup in backups])


def _local_runtime_ignore_contents(existing: str) -> str | None:
    required = (
        "/current-change",
        "/current-sidecars",
        "/specle.dir",
        "/sessions/",
        "/*.json",
        ".*.json",
        "*.lock",
        "*.tmp",
        "/reviews/",
    )
    updated = "".join(
        line
        for line in existing.splitlines(keepends=True)
        if line.rstrip("\r\n") not in V1_OBSOLETE_IGNORE_RULES
    )
    missing = [entry for entry in required if entry not in updated.splitlines()]
    lines = updated.splitlines(keepends=True)
    first_exception = next(
        (index for index, line in enumerate(lines) if line.startswith("!")), None
    )
    if first_exception is not None and (
        missing
        or any(line.rstrip("\r\n") in required for line in lines[first_exception + 1 :])
    ):
        user_rules = "".join(
            line for line in lines if line.rstrip("\r\n") not in required
        )
        return "\n".join(required) + "\n" + user_rules
    if not missing and updated == existing:
        return None
    return (
        updated
        + ("" if not updated or updated.endswith("\n") or not missing else "\n")
        + "\n".join(missing)
        + ("\n" if missing else "")
    )


async def _ensure_runtime_collections(target: anyio.Path) -> None:
    root = anyio.Path((await SpeclePaths.resolve(Path(target))).root)
    for name in (
        CollectionName.CHANGES,
        CollectionName.ARCHIVE,
        CollectionName.CAPABILITY,
    ):
        await (root / name).mkdir(parents=True, exist_ok=True)


async def _update_runtime_ignores(target: anyio.Path) -> None:
    destination = target / ".specle" / ".gitignore"
    await update_locked_text(destination, _local_runtime_ignore_contents)


async def _discover_obsolete_managed_skills(
    skills_root: anyio.Path, incoming_names: set[str]
) -> tuple[anyio.Path, ...]:
    if not await skills_root.is_dir():
        return ()
    obsolete: list[anyio.Path] = []
    async for directory in skills_root.iterdir():
        if not await directory.is_dir() or directory.name in incoming_names:
            continue
        try:
            contents = await read_regular_text(directory / "SKILL.md")
        except (FileNotFoundError, OSError):
            continue
        if _has_specle_managed_text(contents):
            obsolete.append(directory)
    return tuple(sorted(obsolete, key=lambda path: path.name))


async def _discover_obsolete_policies(
    policies_root: anyio.Path, incoming_names: set[str]
) -> tuple[anyio.Path, ...]:
    if not await policies_root.is_dir():
        return ()
    obsolete: list[anyio.Path] = []
    async for path in policies_root.glob("*.md"):
        if path.name in incoming_names:
            continue
        try:
            contents = await read_regular_text(path)
        except (FileNotFoundError, OSError, UnicodeDecodeError):
            continue
        if _has_specle_managed_text(contents):
            obsolete.append(path)
    return tuple(sorted(obsolete, key=lambda path: path.name))


def _has_specle_managed_text(contents: str) -> bool:
    """Identify documents explicitly marked as Specle managed."""
    lines = contents.splitlines()
    if not lines or lines[0] != "---":
        return False
    for line in lines[1:]:
        if line == "---":
            break
        if line == "specle_managed: true":
            return True
    return False


def _read_skill_frontmatter(path: Path, contents: str) -> SkillFrontmatter:
    """Load constrained, schema-validated metadata from one package-owned skill."""
    try:
        values = load(_frontmatter_text(path, contents), _SKILL_FRONTMATTER_SCHEMA).data
    except StrictYAMLError as error:
        detail = getattr(error, "problem", str(error).splitlines()[0])
        raise SkillMetadataError(f"{path} has invalid frontmatter: {detail}") from error

    name = values.get("name")
    specle_group = values.get("specle_group")
    description = values.get("description")
    usage = values.get("usage")
    requires = values.get("requires")
    lifecycle = values.get("lifecycle")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (name, specle_group, description, usage)
    ):
        raise SkillMetadataError(f"{path} has an empty required metadata value")
    if requires is not None and (
        not isinstance(requires, list)
        or not all(isinstance(requirement, str) for requirement in requires)
    ):
        raise SkillMetadataError(f"{path} has an invalid requires value")
    if lifecycle is not None and not isinstance(lifecycle, dict):
        raise SkillMetadataError(f"{path} has an invalid lifecycle value")
    frontmatter: SkillFrontmatter = {
        "name": name,
        "specle_group": specle_group,
        "description": description,
        "usage": usage,
    }
    if values.get("specle_version") is not None:
        frontmatter["specle_version"] = values["specle_version"]
    if requires is not None:
        frontmatter["requires"] = requires
    if lifecycle is not None:
        frontmatter["lifecycle"] = lifecycle
    return frontmatter


def _parse_version(value: str | None, path: Path) -> str | None:
    if value is None:
        return None
    try:
        Version(value)
    except InvalidVersion as error:
        raise SkillMetadataError(f"{path} has an invalid specle_version") from error
    return value


def _frontmatter_text(path: Path, contents: str) -> str:
    """Return delimited frontmatter text or raise a path-specific metadata error."""
    lines = contents.splitlines()
    if not lines or lines[0] != "---":
        raise SkillMetadataError(f"{path} has no frontmatter")

    try:
        end = lines.index("---", 1)
    except ValueError as error:
        raise SkillMetadataError(f"{path} has unterminated frontmatter") from error
    return "\n".join(lines[1:end])
