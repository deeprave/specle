"""Establish project instruction entrypoints and optional Claude skill links."""

import re
import stat
from pathlib import Path

import anyio

from specle.file_writing import replace_text

_ROOT_POINTER = "Read `.agents/AGENTS.md` for the project agent workflow."
_SHARED_DIRECTIONS = (
    (".agents/policies", "Read the applicable guidance in `.agents/policies/`."),
    (".agents/steering", "Read applicable project overrides in `.agents/steering/`."),
    (".agents/project", "Read the project guidance in `.agents/project/`."),
    (".agents/skills", "Use the installed skills in `.agents/skills/`."),
    ("onboard", "If project guidance is missing, prompt the user to run `onboard`."),
)


def _has_direction(content: str, marker: str) -> bool:
    for line in content.splitlines():
        lowered = line.lower()
        if marker.lower() not in lowered:
            continue
        if marker == "onboard" and not re.search(
            r"\b(?:prompt|ask)\b.*\buser\b", lowered
        ):
            continue
        if re.search(
            r"\b(?:not|never|previously|formerly|used to|no longer)\b", lowered
        ):
            continue
        if re.search(
            r"\b(?:read|use|follow|consult|see|refer|run|prompt|discover|inspect|directs?)\b",
            lowered,
        ):
            return True
    return False


async def _ensure_directions(
    path: anyio.Path,
    title: str,
    directions: tuple[tuple[str, str], ...],
    *,
    initial: str | None = None,
) -> None:
    if await path.exists() or await path.is_symlink():
        content = await path.read_text()
    else:
        content = initial if initial is not None else f"# {title}\n"
    missing = [
        sentence
        for marker, sentence in directions
        if not _has_direction(content, marker)
    ]
    if missing:
        separator = "\n" if content.endswith("\n") else "\n\n"
        content = content + separator + "\n\n".join(missing) + "\n"
        await path.parent.mkdir(parents=True, exist_ok=True)
        destination = await path.resolve() if await path.is_symlink() else path
        mode = (
            stat.S_IMODE((await destination.stat()).st_mode)
            if await destination.exists()
            else None
        )
        await replace_text(destination, content, mode=mode)
    elif not await path.exists():
        await replace_text(path, content)


async def has_claude(target: Path) -> bool:
    root = anyio.Path(target)
    return await (root / ".claude").exists() or await (root / "CLAUDE.md").exists()


async def bootstrap(target: Path, source: Path, *, claude: bool) -> None:
    root = anyio.Path(target)
    await _ensure_directions(
        root / "AGENTS.md",
        "Agent instructions",
        ((".agents/AGENTS.md", _ROOT_POINTER),),
    )
    blueprint = anyio.Path(source) / "AGENTS.md"
    shared = root / ".agents" / "AGENTS.md"
    initial = (
        await blueprint.read_text()
        if not await shared.exists()
        and not await shared.is_symlink()
        and await blueprint.is_file()
        else None
    )
    await _ensure_directions(
        shared, "Shared agent workflow", _SHARED_DIRECTIONS, initial=initial
    )
    if claude:
        await _ensure_directions(
            root / "CLAUDE.md",
            "Claude instructions",
            ((".agents/AGENTS.md", _ROOT_POINTER),),
        )


async def link_claude_skills(target: Path, names: tuple[str, ...]) -> None:
    root = anyio.Path(target)
    if not await has_claude(target):
        return
    claude = root / ".claude"
    skills = claude / "skills"
    if await claude.is_symlink() or await skills.is_symlink():
        return
    await skills.mkdir(parents=True, exist_ok=True)
    for name in names:
        link = skills / name
        if not await link.exists() and not await link.is_symlink():
            await link.symlink_to(
                Path("../../.agents/skills") / name, target_is_directory=True
            )
