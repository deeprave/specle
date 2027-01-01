"""Preflight and retire local managed guidance during shared conversion."""

import json
from pathlib import Path

import anyio

from specle.bootstrap import ensure_shared_review_resources, retired_claude_skill_links
from specle.change_record import is_change_name
from specle.file_writing import replace_text
from specle.inventory import _has_specle_managed_text, _user_owned_skill_resource


async def _retiring_skills(project: Path, shared: Path) -> set[str]:
    journal = anyio.Path(project) / ".specle" / ".guidance-retirement.json"
    if await journal.is_symlink():
        raise ValueError(f"invalid guidance retirement journal: {journal}")
    try:
        state = json.loads(await journal.read_text())
    except FileNotFoundError:
        return set()
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or state.get("destination") != str(await anyio.Path(shared).resolve())
        or not isinstance(state.get("skills"), list)
        or not all(
            isinstance(name, str) and is_change_name(name) for name in state["skills"]
        )
    ):
        raise ValueError(f"invalid guidance retirement journal: {journal}")
    return set(state["skills"])


async def _walk(root: anyio.Path) -> tuple[list[anyio.Path], list[anyio.Path]]:
    if not await root.is_dir() or await root.is_symlink() or await root.is_junction():
        return [], []
    files: list[anyio.Path] = []
    directories: list[anyio.Path] = [root]
    pending = [root]
    while pending:
        async for item in pending.pop().iterdir():
            if await item.is_symlink() or await item.is_junction():
                files.append(item)
            elif await item.is_dir():
                directories.append(item)
                pending.append(item)
            else:
                files.append(item)
    return files, directories


async def _files(root: anyio.Path) -> list[anyio.Path]:
    files, _ = await _walk(root)
    return files


async def plan_local_guidance(
    project: Path, source: Path, shared: Path, names: list[str], *, links: bool
) -> tuple[list[anyio.Path], list[str]]:
    """Identify owned paths without changing project guidance."""
    agents = anyio.Path(project) / ".agents"
    source_root = anyio.Path(source)
    removals: list[anyio.Path] = []
    issues: list[str] = []
    retiring = await _retiring_skills(project, shared)
    skills = agents / "skills"
    if await agents.is_symlink() or await skills.is_symlink():
        return [], [f"project skill directory is a symlink: {skills}"]
    if await skills.is_dir():
        async for skill in skills.iterdir():
            if (
                not await skill.is_dir()
                or await skill.is_symlink()
                or await skill.is_junction()
            ):
                continue
            marker = skill / "SKILL.md"
            try:
                owned = _has_specle_managed_text(await marker.read_text())
            except FileNotFoundError:
                owned = False
            except (OSError, UnicodeError) as error:
                issues.append(f"cannot inspect skill ownership {marker}: {error}")
                continue
            if not owned:
                if skill.name in retiring and not await _files(skill):
                    removals.append(marker)
                    continue
                if links and skill.name in names:
                    issues.append(f"preserved existing skill path: {skill}")
                continue
            unexpected = []
            for item in await _files(skill):
                relative = Path(item.relative_to(skill))
                if await item.is_symlink() or await item.is_junction():
                    unexpected.append(item)
                elif _user_owned_skill_resource(skill.name, relative):
                    destination = agents / "project" / "indie-review" / relative
                    if (
                        await destination.exists()
                        and await destination.read_bytes() != await item.read_bytes()
                    ):
                        issues.append(f"project review resource differs: {destination}")
                    else:
                        removals.append(item)
                elif (
                    relative == Path("SKILL.md")
                    or await (source_root / "skills" / skill.name / relative).is_file()
                    or (skill.name == "specle" and relative == Path("index.json"))
                ):
                    removals.append(item)
                else:
                    unexpected.append(item)
            if links and skill.name in names and unexpected:
                issues.append(
                    f"project-owned files prevent replacing skill path: {skill}"
                )
    for collection in ("policies", "workflows"):
        folder = agents / collection
        if not await folder.is_dir() or await folder.is_symlink():
            continue
        async for file in folder.glob("*.md"):
            if not await file.is_symlink() and _has_specle_managed_text(
                await file.read_text()
            ):
                removals.append(file)
    if links:
        for name in names:
            skill = skills / name
            if await skill.is_symlink() or await skill.is_junction():
                if (
                    await skill.resolve()
                    != await (anyio.Path(shared) / "skills" / name).resolve()
                ):
                    issues.append(f"preserved existing skill path: {skill}")
            elif await skill.exists() and not await skill.is_dir():
                issues.append(f"preserved existing skill path: {skill}")
    return removals, issues


async def retire_local_guidance(
    project: Path, source: Path, shared: Path, removals: list[anyio.Path]
) -> None:
    """Preserve user resources, then remove identified managed paths only."""
    await ensure_shared_review_resources(project, source)
    agents = anyio.Path(project) / ".agents"
    names = {
        item.parent.name
        for item in removals
        if item.name == "SKILL.md" and item.parent.parent == agents / "skills"
    }
    names.update(await _retiring_skills(project, shared))
    journal = anyio.Path(project) / ".specle" / ".guidance-retirement.json"
    if names:
        await replace_text(
            journal,
            json.dumps(
                {
                    "version": 1,
                    "destination": str(await anyio.Path(shared).resolve()),
                    "skills": sorted(names),
                }
            )
            + "\n",
        )
    for link in await retired_claude_skill_links(project, tuple(names)):
        await link.unlink()
    directories: set[anyio.Path] = set()
    for name in names:
        skill = agents / "skills" / name
        _, subdirectories = await _walk(skill)
        directories.update(subdirectories)
    # Keep ownership markers until every other known managed file is retired,
    # so an interrupted conversion can identify the remaining files on retry.
    for item in sorted(removals, key=lambda path: path.name == "SKILL.md"):
        await item.unlink(missing_ok=True)
        parent = item.parent
        while parent != agents and parent != agents.parent:
            directories.add(parent)
            parent = parent.parent
    for directory in sorted(
        directories, key=lambda item: len(item.parts), reverse=True
    ):
        try:
            await directory.rmdir()
        except OSError:
            pass
    await journal.unlink(missing_ok=True)
