"""Detection of managed records awaiting the version 1 terminology migration."""

from pathlib import Path

import anyio

from specle.bootstrap import has_claude, link_claude_skills
from specle.file_reading import read_regular_text
from specle.file_writing import replace_text
from specle.paths import ArtifactName, CollectionName

V1_OBSOLETE_IGNORE_RULES = frozenset(
    {
        "/specs/*/.*.json",
        "/*.tmp",
        "/*.lock",
        "/*/.lock",
        "/specs/*.lock",
        "/specs/*/*.tmp",
        "/specs/.lock",
        "/archive/.lock",
        "/capability/.lock",
        "/specs/*/.pause.json",
        "/specs/*/.paused.json",
        "/specs/*/.cancelled-pause.json",
        "/archive/*/.pause.json",
        "/archive/*/.paused.json",
        "/archive/*/.cancelled-pause.json",
    }
)

_GUIDANCE = (
    Path("skills/migrate-from-v1/SKILL.md"),
    Path("policies/migration-from-v1.md"),
)


async def guidance_plan(
    source: Path, target: Path, *, managed_root: Path | None = None
) -> tuple[tuple[anyio.Path, str], ...]:
    """Check destinations before changing a deployment and plan missing documents."""
    documents: list[tuple[anyio.Path, str]] = []
    for relative in _GUIDANCE:
        text = await read_regular_text(anyio.Path(source / relative))
        destination = anyio.Path((managed_root or target / ".agents") / relative)
        try:
            existing = await read_regular_text(destination)
        except FileNotFoundError:
            if relative.parts[0] == "skills" and await destination.parent.exists():
                raise ValueError(
                    f"migration skill destination already exists: {destination.parent}"
                ) from None
            documents.append((destination, text))
        else:
            if existing != text:
                raise ValueError(
                    f"migration guidance destination already exists: {destination}"
                )
    return tuple(documents)


async def install_guidance(
    source: Path, target: Path, *, managed_root: Path | None = None
) -> None:
    """Install the temporary migration documents without replacing other content."""
    documents = await guidance_plan(source, target, managed_root=managed_root)
    for destination, text in documents:
        await destination.parent.mkdir(parents=True, exist_ok=True)
        await replace_text(destination, text, mode=0o644)


async def install_claude_link(target: Path) -> None:
    """Record ownership before creating the optional Claude link."""
    link = anyio.Path(target / ".claude/skills/migrate-from-v1")
    if await link.exists() or await link.is_symlink():
        return
    claude = anyio.Path(target / ".claude")
    if (
        not await has_claude(target)
        or await claude.is_symlink()
        or await (claude / "skills").is_symlink()
    ):
        return
    marker = anyio.Path(target / ".agents/skills/migrate-from-v1/.claude-link-created")
    created = False
    try:
        if not await marker.is_file():
            async with await marker.open("x", encoding="utf-8") as handle:
                await handle.write("created by Specle\n")
            created = True
        await link_claude_skills(target, ("migrate-from-v1",))
        if created and (
            not await link.is_symlink()
            or await link.readlink() != Path("../../.agents/skills/migrate-from-v1")
        ):
            await marker.unlink()
    except BaseException:
        with anyio.CancelScope(shield=True):
            if created and not await link.is_symlink():
                await marker.unlink(missing_ok=True)
        raise


async def guidance_to_retire(
    source: Path, target: Path, *, managed_root: Path | None = None
) -> tuple[anyio.Path, ...]:
    """Identify unchanged temporary documents eligible for retirement."""
    documents: list[anyio.Path] = []
    for relative in _GUIDANCE:
        destination = anyio.Path((managed_root or target / ".agents") / relative)
        try:
            existing = await read_regular_text(destination)
        except FileNotFoundError:
            continue
        expected = await read_regular_text(anyio.Path(source / relative))
        if existing != expected:
            raise ValueError(f"migration guidance was modified: {destination}")
        documents.append(destination)
    link = anyio.Path(target / ".claude/skills/migrate-from-v1")
    marker = anyio.Path(
        (managed_root or target / ".agents")
        / "skills/migrate-from-v1/.claude-link-created"
    )
    if await marker.is_file():
        if await link.is_symlink() and await link.readlink() == Path(
            "../../.agents/skills/migrate-from-v1"
        ):
            documents.insert(0, link)
        documents.insert(0, marker)
    return tuple(documents)


async def pending_records(control_root: Path) -> tuple[Path, ...]:
    """Find old or incomplete change directories without reading their contents."""
    root = anyio.Path(control_root)
    pending: list[Path] = []
    for collection in (
        "specs",
        CollectionName.CHANGES,
        CollectionName.ARCHIVE,
    ):
        directory = root / collection
        if not await directory.is_dir():
            if await directory.exists() or await directory.is_symlink():
                pending.append(Path(directory))
            continue
        async for record in directory.iterdir():
            if record.name.startswith(".") or not await record.is_dir():
                continue
            old_story = await (record / "spec.md").is_file()
            new_story = await (record / ArtifactName.STORY).is_file()
            if collection == "specs" or old_story or not new_story:
                pending.append(Path(record))
    return tuple(sorted(pending))
