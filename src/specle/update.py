"""Version-aware update planning for a scanned Specle distribution."""

from __future__ import annotations

from pathlib import Path

import anyio
from packaging.version import Version

from specle.inventory import DistributionInventory, indie_review_resources
from specle.update_models import (
    UpdateAction,
    UpdatePlan,
)


async def build_update_plan(
    blueprint: DistributionInventory,
    installed: DistributionInventory,
    target_directory: Path,
) -> UpdatePlan:
    """Plan an atomic managed-content update from scanned inventory facts."""
    blueprint_skills = {skill.metadata.name: skill for skill in blueprint.skills}
    installed_skills = {skill.metadata.name: skill for skill in installed.skills}
    unmarked_conflicts = {
        Path("skills") / skill_file.parent.name
        for skill_file in installed.unmanaged_skill_files
        if skill_file.parent.name in blueprint_skills
    }
    actions: list[UpdateAction] = [
        UpdateAction("replace-skill", path, requires_confirmation=True)
        for path in sorted(unmarked_conflicts)
    ]
    for name in sorted(set(blueprint_skills) | set(installed_skills)):
        path = Path("skills") / name
        if path in unmarked_conflicts:
            continue
        current = blueprint_skills.get(name)
        existing = installed_skills.get(name)
        if current is None:
            if existing is not None:
                actions.append(
                    UpdateAction(
                        "remove",
                        path,
                    )
                )
        elif existing is None:
            actions.append(UpdateAction("add", path))
        elif _is_newer(
            existing.metadata.specle_version, current.metadata.specle_version
        ):
            actions.append(UpdateAction("upgrade", path, force_only=True))
        elif (
            _needs_update(
                existing.metadata.specle_version, current.metadata.specle_version
            )
            or existing.update_repair
        ):
            actions.append(
                UpdateAction(
                    "upgrade",
                    path,
                )
            )

    skill_actions = {action.path for action in actions}
    for path in await indie_review_resources(blueprint.root):
        skill_path = Path(*path.parts[:2])
        target = anyio.Path(target_directory) / ".agents" / path
        if (
            path.parts[1] in installed_skills
            and skill_path not in skill_actions
            and not await target.exists()
            and not await target.is_symlink()
        ):
            actions.append(UpdateAction("add", path))

    blueprint_resources = {
        resource.path: resource.version for resource in blueprint.resources
    }
    installed_resources = {
        resource.path: resource.version for resource in installed.resources
    }
    policy_paths = set(blueprint_resources) | set(installed_resources)
    unmanaged_resources = set(installed.unmanaged_resources)
    for path in sorted(policy_paths):
        current = blueprint_resources.get(path)
        existing = installed_resources.get(path)
        if path not in blueprint_resources:
            if path in installed_resources:
                actions.append(UpdateAction("remove", path))
        elif path not in installed_resources:
            actions.append(
                UpdateAction(
                    "add", path, requires_confirmation=path in unmanaged_resources
                )
            )
        elif _is_newer(existing, current):
            actions.append(UpdateAction("upgrade", path, force_only=True))
        elif _needs_update(existing, current):
            actions.append(UpdateAction("upgrade", path))

    project_root = anyio.Path(target_directory) / ".agents" / "project"
    if await project_root.exists() and not await project_root.is_dir():
        guidance = ("project guidance has an unexpected path type; run onboard",)
    elif not await project_root.is_dir():
        guidance = ("project guidance is missing; run onboard",)
    elif not await (project_root / "README.md").is_file():
        guidance = ("project README is missing; run onboard",)
    else:
        guidance = ()
    return UpdatePlan(
        tuple(actions),
        guidance,
    )


def _needs_update(installed: str | None, blueprint: str | None) -> bool:
    if installed is None:
        return blueprint is not None
    if blueprint is None:
        return False
    return Version(installed) < Version(blueprint)


def _is_newer(installed: str | None, blueprint: str | None) -> bool:
    return (
        installed is not None
        and blueprint is not None
        and Version(installed) > Version(blueprint)
    )
