"""Initialise and bind a project's shared control directory."""

import json
import math
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import anyio

from specle.file_writing import replace_text
from specle.migration_records import (
    _prepare_auxiliary_file,
    cleanup_records,
    migration_ready,
    preflight_duplicate,
    preflight_source,
    prepare_records,
    verify_prepared,
)
from specle.paths import SpeclePaths, ensure_control_ignores, project_name
from specle.project_registry import (
    ProjectRegistryError,
    check_project,
    lookup_project,
    primary_checkout,
    register_project,
)
from specle.state_enums import ChangeKind, ChangeStatus

_GUIDANCE_MARKER = ".specle-shared-guidance"
_GUIDANCE_MARKER_CONTENT = "specle shared guidance v1\n"


async def _project_key(project: Path, shared: Path) -> str:
    if await anyio.Path(shared).is_dir():
        registered = await lookup_project(shared, project)
        if registered:
            return registered
    return await project_name(project)


class SharedControlError(ValueError):
    """A project cannot safely bind to the requested control directory."""


async def _prepare_collections(local: anyio.Path, shared: anyio.Path) -> None:
    for root in (local, shared):
        for collection in ("archive", "capability", "changes", "sessions"):
            folder = root / collection
            if await folder.is_symlink() or await folder.is_junction():
                raise SharedControlError(
                    f"linked control collection cannot be migrated: {folder}"
                )
            await folder.mkdir(parents=True, exist_ok=True)


async def _check_binding(project: anyio.Path, shared: anyio.Path) -> bool:
    binding = project / ".specle" / "specle.dir"
    if await binding.is_symlink():
        raise SharedControlError(f"project control binding is a symlink: {binding}")
    try:
        existing = (await binding.read_text()).strip()
    except FileNotFoundError:
        return False
    if not existing:
        return False
    target = anyio.Path(existing)
    if not target.is_absolute():
        target = project / target
    if await target.resolve() != await shared.resolve():
        raise SharedControlError("project already has a different control binding")
    return True


async def prepare_shared_control(project: Path, control: Path) -> Path:
    """Prepare and verify independent copies while retaining local authority."""
    root = await (await anyio.Path(project).expanduser()).resolve()
    shared = await (await anyio.Path(control).expanduser()).resolve()
    if not await root.is_dir():
        raise SharedControlError(f"project directory is unavailable: {root}")
    if await shared.exists() and not await shared.is_dir():
        raise SharedControlError(f"shared control path is not a directory: {shared}")
    await _check_binding(root, shared)
    local = root / ".specle"
    local_resolved = await local.resolve()
    current_control = await anyio.Path(
        (await SpeclePaths.resolve(Path(root), require_control=False)).root
    ).resolve()
    if current_control not in {local_resolved, shared}:
        raise SharedControlError(
            f"project currently uses a different control directory: {current_control}"
        )
    if (
        local_resolved == shared
        or local_resolved in shared.parents
        or shared in local_resolved.parents
    ):
        raise SharedControlError(
            "shared and local control directories must not overlap"
        )
    await local.mkdir(parents=True, exist_ok=True)
    await shared.mkdir(parents=True, exist_ok=True)
    await _prepare_collections(local, shared)
    bound = await _check_binding(root, shared)
    if bound and await migration_ready(local, shared):
        return Path(shared)
    legacy = local / "specs"
    legacy_present = False
    if await legacy.is_dir():
        async for entry in legacy.iterdir():
            if entry.name not in {
                ".lock",
                ".gitignore",
            } and not entry.name.endswith(".lock"):
                legacy_present = True
    issues = await preflight_shared_records(Path(root), Path(shared))
    if issues:
        raise SharedControlError(
            "shared migration preflight failed:\n" + "\n".join(issues)
        )
    project_key = await _project_key(Path(root), Path(shared))
    await ensure_control_ignores(Path(local))
    await ensure_control_ignores(Path(shared))
    errors = await prepare_records(local, shared, project=project_key)
    if legacy_present:
        errors.append("local legacy records require migration before binding")
    if errors:
        raise SharedControlError(
            "incomplete local records migration:\n"
            + "\n".join(errors)
            + "\nChoose how to resolve each item, then retry."
        )
    return Path(shared)


async def connect_shared_control(project: Path, control: Path) -> None:
    """Revalidate prepared content and publish the binding as final cutover."""
    root = await anyio.Path(project).resolve()
    shared = await anyio.Path(control).resolve()
    local = root / ".specle"
    project_key = await _project_key(Path(root), Path(shared))
    await _prepare_collections(local, shared)
    bound = await _check_binding(root, shared)
    if bound and await migration_ready(local, shared):
        try:
            await register_project(
                Path(shared), project_key, await primary_checkout(Path(root))
            )
        except (ProjectRegistryError, OSError) as error:
            raise SharedControlError(
                f"shared binding exists but project registration is incomplete: {error}"
            ) from error
        return
    issues = await preflight_shared_records(Path(root), Path(shared))
    if issues:
        raise SharedControlError(
            "shared migration preflight failed:\n" + "\n".join(issues)
        )
    errors = await prepare_records(local, shared, project=project_key)
    if errors:
        raise SharedControlError(
            "incomplete local records migration:\n"
            + "\n".join(errors)
            + "\nChoose how to resolve each item, then retry."
        )
    errors = await verify_prepared(local, shared)
    if errors:
        raise SharedControlError(
            "incomplete local records migration:\n"
            + "\n".join(errors)
            + "\nChoose how to resolve each item, then retry."
        )
    try:
        await register_project(
            Path(shared), project_key, await primary_checkout(Path(root))
        )
        if not await _check_binding(root, shared):
            await replace_text(local / "specle.dir", str(shared) + "\n")
    except (ProjectRegistryError, OSError) as error:
        raise SharedControlError(
            f"shared connection incomplete; retry: {error}"
        ) from error


async def cleanup_shared_control(project: Path, control: Path) -> None:
    root = await anyio.Path(project).resolve()
    shared = await anyio.Path(control).resolve()
    local = root / ".specle"
    await _prepare_collections(local, shared)
    errors = await cleanup_records(local, shared)
    if errors:
        raise SharedControlError(
            "shared connection established but local cleanup is incomplete:\n"
            + "\n".join(errors)
        )


async def _duplicate_records(local: anyio.Path, shared: anyio.Path) -> bool:
    """Compare identity and substantive evidence without choosing a winner."""
    try:
        left = json.loads(await (local / "status.json").read_text())
        right = json.loads(await (shared / "status.json").read_text())
        if not isinstance(left, dict) or not isinstance(right, dict):
            raise TypeError("status must be an object")
        kind = left.get("kind")
        if (
            not isinstance(kind, str)
            or ChangeKind.from_string(kind) is None
            or kind != right.get("kind")
        ):
            return False
        created = left.get("created_at")
        if (
            isinstance(created, bool)
            or not isinstance(created, (int, float))
            or not math.isfinite(created)
            or created != right.get("created_at")
        ):
            return False
        for status in (left.get("status"), right.get("status")):
            if not isinstance(status, str) or ChangeStatus.from_string(status) is None:
                return False
        if (
            left.get("project")
            and right.get("project")
            and left["project"] != right["project"]
        ):
            return False
        comparable = 0
        for name in ("story.md", "requirements.md", "acceptance.md"):
            first, second = local / name, shared / name
            if not await first.exists() or not await second.exists():
                continue
            left_text, right_text = await first.read_text(), await second.read_text()
            if not left_text.strip() or not right_text.strip():
                return False
            comparable += 1
            if (
                SequenceMatcher(None, left_text, right_text, autojunk=False).ratio()
                < 0.9
            ):
                return False
        if not comparable:
            return False
        ignored = {"project", "updated_at"}
        a = json.dumps(
            {k: v for k, v in left.items() if k not in ignored}, sort_keys=True
        )
        b = json.dumps(
            {k: v for k, v in right.items() if k not in ignored}, sort_keys=True
        )
        return SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.9
    except (OSError, UnicodeError, ValueError, TypeError, OverflowError) as error:
        raise SharedControlError(
            f"cannot inspect collision {local} and {shared}: {error}"
        ) from error


async def preflight_shared_records(project: Path, shared: Path) -> list[str]:
    """Report every unverified local/shared identity collision without mutation."""
    local = anyio.Path(project) / ".specle"
    destination = anyio.Path(shared)
    registration_issues: list[str] = []
    try:
        project_key = await _project_key(project, shared)
        await check_project(shared, project_key, await primary_checkout(project))
    except (ProjectRegistryError, OSError) as error:
        registration_issues.append(f"project registration conflict: {error}")
        project_key = await project_name(project)
    if await local.is_symlink() or await local.is_junction():
        raise SharedControlError(
            f"linked local control directory cannot be migrated: {local}"
        )
    for name in ("current-change", "current-sidecars"):
        selector = local / name
        if await selector.is_symlink() or await selector.is_junction():
            raise SharedControlError(f"invalid local work selector: {selector}")
        try:
            selected = (await selector.read_text()).strip()
        except FileNotFoundError:
            continue
        if selected:
            raise SharedControlError(
                f"shared migration requires no selected work: {selector}"
            )
    if await local.resolve() == await destination.resolve():
        return registration_issues
    previous: dict[str, object] = {}
    journal = local / ".shared-migration.json"
    try:
        state = json.loads(await journal.read_text())
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError, ValueError) as error:
        raise SharedControlError(
            f"cannot inspect migration journal: {journal}"
        ) from error
    else:
        if (
            not isinstance(state, dict)
            or state.get("version") != 1
            or state.get("destination") != str(await destination.resolve())
            or not isinstance(state.get("records"), dict)
        ):
            raise SharedControlError(
                f"invalid or conflicting migration journal: {journal}"
            )
        previous = state["records"]
    sources = []
    targets = []
    collisions = registration_issues
    for collection in ("changes", "archive"):
        for root, result in ((local, sources), (destination, targets)):
            folder = root / collection
            if await folder.is_symlink() or await folder.is_junction():
                raise SharedControlError(
                    f"linked control collection cannot be migrated: {folder}"
                )
            if not await folder.exists():
                continue
            if not await folder.is_dir():
                raise SharedControlError(f"not a record collection: {folder}")
            async for entry in folder.iterdir():
                if entry.name in {".lock", ".gitignore"} or entry.name.endswith(
                    ".lock"
                ):
                    continue
                if root == local and entry.name.startswith("."):
                    collisions.append(f"unexpected local collection entry: {entry}")
                elif root == local and not await entry.is_dir():
                    collisions.append(f"not a change directory: {entry}")
                elif not entry.name.startswith("."):
                    result.append((collection, entry))
    for collection, source in sorted(sources, key=lambda item: str(item[1])):
        try:
            await preflight_source(source, project=project_key)
        except (OSError, UnicodeError, ValueError) as error:
            collisions.append(str(error))
        if collection != "changes":
            continue
        marker = source / ".paused.json"
        try:
            if await marker.is_symlink() or await marker.is_junction():
                raise ValueError("linked pause marker")
            value = json.loads(await marker.read_text())
            if (
                not isinstance(value, dict)
                or value.get("spec") != source.name
                or "stash_ref" not in value
                or not isinstance(value["stash_ref"], (str, type(None)))
                or value["stash_ref"] == ""
            ):
                raise ValueError("invalid pause marker")
            if value["stash_ref"]:
                collisions.append(
                    f"paused change {source.name} has a protected stash; resume it before migration"
                )
            else:
                collisions.append(
                    f"paused change {source.name} must be resumed before migration"
                )
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError, ValueError) as error:
            collisions.append(f"cannot inspect pause marker {marker}: {error}")
    for index, (collection, source) in enumerate(sources):
        for other_collection, other in sources[index + 1 :]:
            if (
                unicodedata.normalize("NFC", source.name).casefold()
                == unicodedata.normalize("NFC", other.name).casefold()
            ):
                collisions.append(
                    f"local {collection}/{source.name} conflicts with local {other_collection}/{other.name}"
                )
    for source_collection, source in sorted(sources, key=lambda item: str(item[1])):
        for target_collection, target in sorted(targets, key=lambda item: str(item[1])):
            if (
                unicodedata.normalize("NFC", source.name).casefold()
                != unicodedata.normalize("NFC", target.name).casefold()
            ):
                continue
            if not await target.is_dir() or await target.is_symlink():
                collisions.append(
                    f"{source_collection}/{source.name} conflicts with shared entry {target}"
                )
                continue
            if source_collection == target_collection:
                key = f"{source_collection}/{source.name}"
                evidence = previous.get(key)
                if (
                    source.name == target.name
                    and isinstance(evidence, dict)
                    and isinstance(evidence.get("source"), str)
                    and isinstance(evidence.get("destination"), str)
                ):
                    # A prior verified copy is reconciled per record on retry.
                    continue
                try:
                    if await _duplicate_records(source, target):
                        collisions.extend(
                            await preflight_duplicate(
                                source, target, project=project_key
                            )
                        )
                        continue
                except (OSError, UnicodeError, ValueError) as error:
                    collisions.append(str(error))
                    continue
            collisions.append(
                f"{source_collection}/{source.name} conflicts with shared {target_collection}/{target.name}"
            )
    auxiliary: list[tuple[anyio.Path, bool]] = []
    context = local / "context.json"
    if await context.exists() or await context.is_symlink():
        auxiliary.append((context, False))
    for collection in ("sessions", "capability"):
        folder = local / collection
        if not await folder.exists():
            continue
        if (
            await folder.is_symlink()
            or await folder.is_junction()
            or not await folder.is_dir()
        ):
            collisions.append(f"invalid local collection: {folder}")
            continue
        async for entry in folder.iterdir():
            if entry.name in {".lock", ".gitignore"} or entry.name.endswith(".lock"):
                continue
            if entry.name.startswith("."):
                collisions.append(f"unexpected local collection entry: {entry}")
                continue
            auxiliary.append((entry, collection == "sessions"))
    for source, session in auxiliary:
        target = destination / source.relative_to(local)
        try:
            await _prepare_auxiliary_file(
                source, target, project=project_key, session=session, preflight=True
            )
        except (OSError, UnicodeError, ValueError) as error:
            collisions.append(f"{source.relative_to(local)}: {error}")
    return collisions


async def has_shared_guidance(managed: Path) -> bool:
    """Recognise an explicitly established shared guidance installation."""
    marker = anyio.Path(managed) / _GUIDANCE_MARKER
    if await marker.is_symlink():
        raise SharedControlError(f"invalid shared guidance marker: {marker}")
    try:
        content = await marker.read_text()
    except FileNotFoundError:
        return False
    except (OSError, UnicodeError) as error:
        raise SharedControlError(
            f"cannot read shared guidance marker: {marker}"
        ) from error
    if content != _GUIDANCE_MARKER_CONTENT:
        raise SharedControlError(f"invalid shared guidance marker: {marker}")
    return True


async def mark_shared_guidance(managed: Path) -> None:
    """Create an ownership marker without replacing an existing file."""
    marker = anyio.Path(managed) / _GUIDANCE_MARKER
    try:
        async with await marker.open("x", encoding="utf-8") as handle:
            await handle.write(_GUIDANCE_MARKER_CONTENT)
    except FileExistsError:
        if not await has_shared_guidance(managed):
            raise SharedControlError(
                f"invalid shared guidance marker: {marker}"
            ) from None


async def managed_agents_root(target: Path) -> Path:
    """Resolve the installed managed guidance for this worktree."""
    paths = await SpeclePaths.resolve(target)
    shared = paths.root / ".agents"
    if await has_shared_guidance(shared):
        return shared
    return target / ".agents"
