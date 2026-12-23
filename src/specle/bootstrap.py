"""Establish project instruction entrypoints and optional Claude skill links."""

import re
import stat
from pathlib import Path

import anyio

from specle.file_writing import replace_text

_ROOT_POINTER = "Read `.agents/AGENTS.md` for the project agent workflow."
_LEGACY_ONBOARDING_EXAMPLE = """```md
<!-- agents-onboard:start -->
This repository has not yet established `.agents/project/` guidance. Use the `onboard` skill before feature work, then remove this marked bootstrap block.
<!-- agents-onboard:end -->
```"""
_FORMATTED_ONBOARDING_EXAMPLE = """```md
<!-- agents-onboard:start -->

This repository has not yet established `.agents/project/` guidance. Use the `onboard` skill before change work, then remove this marked bootstrap block.
<!-- agents-onboard:end -->
```"""
_SHARED_DIRECTIONS = (
    (".agents/policies", "Read the applicable guidance in `.agents/policies/`."),
    (".agents/steering", "Read applicable project overrides in `.agents/steering/`."),
    (".agents/project", "Read the project guidance in `.agents/project/`."),
    (".agents/skills", "Use the installed skills in `.agents/skills/`."),
    ("onboard", "If project guidance is missing, prompt the user to run `onboard`."),
)


def _active_markdown(content: str) -> tuple[list[str], bool]:
    lines: list[str] = []
    fence: tuple[str, int] | None = None
    comment = False
    for line in content.splitlines():
        if not comment:
            match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if match:
                marker_text = match.group(1)
                if fence is None:
                    fence = (marker_text[0], len(marker_text))
                elif (
                    marker_text[0] == fence[0]
                    and len(marker_text) >= fence[1]
                    and not line[match.end() :].strip()
                ):
                    fence = None
                continue
        if fence is not None:
            continue
        visible = ""
        while line:
            if comment:
                end = line.find("-->")
                if end < 0:
                    break
                line = line[end + 3 :]
                comment = False
            else:
                start = line.find("<!--")
                if start < 0:
                    visible += line
                    break
                visible += line[:start]
                line = line[start + 4 :]
                comment = True
        lines.append(visible)
    return lines, comment or fence is not None


def _has_direction(lines: list[str], marker: str) -> bool:
    for line in lines:
        lowered = line.lower()
        if marker.lower() not in lowered or "?" in line:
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
    lines, unclosed = _active_markdown(content)
    missing = [
        sentence for marker, sentence in directions if not _has_direction(lines, marker)
    ]
    if missing and unclosed:
        raise ValueError(f"unclosed Markdown fence or comment in {path}")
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


async def normalise_shared_onboarding_example(target: Path) -> None:
    """Add Prettier's blank line to the canonical legacy onboarding example."""
    path = anyio.Path(target) / ".agents" / "AGENTS.md"
    if not await path.exists() and not await path.is_symlink():
        return
    content = await path.read_text()
    formatted = content.replace(
        _LEGACY_ONBOARDING_EXAMPLE, _FORMATTED_ONBOARDING_EXAMPLE
    )
    if formatted == content:
        return
    destination = await path.resolve() if await path.is_symlink() else path
    mode = stat.S_IMODE((await destination.stat()).st_mode)
    await replace_text(destination, formatted, mode=mode)


async def has_claude(target: Path) -> bool:
    root = anyio.Path(target)
    return await (root / ".claude").is_dir() or await (root / "CLAUDE.md").is_file()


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
    await normalise_shared_onboarding_example(target)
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


async def retired_claude_skill_links(
    target: Path, names: tuple[str, ...]
) -> tuple[anyio.Path, ...]:
    """Find only links matching Specle's generated targets for retired skills."""
    root = anyio.Path(target)
    claude = root / ".claude"
    skills = claude / "skills"
    if await claude.is_symlink() or await skills.is_symlink():
        return ()
    result = []
    for name in names:
        link = skills / name
        if await link.is_symlink() and await link.readlink() == (
            Path("../../.agents/skills") / name
        ):
            result.append(link)
    return tuple(result)
