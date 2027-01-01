"""Rename change records and their live references."""

import json
import re
from contextlib import AsyncExitStack
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name, record_cache
from specle.collection_locks import collection_lock
from specle.file_reading import read_regular_text
from specle.file_writing import replace_text
from specle.paths import SpeclePaths
from specle.reconcile import ReconcileError, _matches, identity


def _rename_document_references(
    text: str, old: str, new: str, *, legacy: bool = False
) -> str:
    def code_span(match: re.Match[str]) -> str:
        content = match.group(1)
        if content == old or content.startswith(old + "/"):
            content = new + content[len(old) :]
        return "`" + content + "`"

    if legacy:
        text = re.sub(r"(?<!`)`([^`\n]+)`(?!`)", code_span, text)
    text = re.sub(
        r"(\.specle/(?:changes|archive)/)" + re.escape(old) + r"(?![\w-])",
        lambda match: match.group(1) + new,
        text,
    )
    return re.sub(
        r"(\]\((?:\.\./)+)" + re.escape(old) + r"(?=/)",
        lambda match: match.group(1) + new,
        text,
    )


def _legacy_recovery_references(text: str, old: str, new: str) -> str:
    """Preserve transformations recorded by earlier paused renames."""
    return _rename_document_references(text, old, new, legacy=True)


async def _extra_live_updates(
    paths: SpeclePaths, old: str, new: str, *, exact: bool = False
) -> dict[anyio.Path, tuple[str, str]]:
    changes = anyio.Path(paths.changes)
    capability = anyio.Path(paths.capability)
    updates: dict[anyio.Path, tuple[str, str]] = {}
    async for directory in changes.iterdir():
        if directory.name.startswith(".") or not await directory.is_dir():
            continue
        if await directory.is_symlink() or await directory.is_junction():
            raise ReconcileError(f"cannot inspect linked change directory: {directory}")
        async for file in directory.glob("*.md"):
            if await file.is_symlink():
                raise ReconcileError(f"cannot inspect linked change document: {file}")
            original = (await file.read_bytes()).decode("utf-8")
            updated = _rename_document_references(original, old, new)
            if updated != original:
                updates[file] = (original, updated)
    async for file in capability.glob("*.md"):
        if await file.is_symlink():
            raise ReconcileError(f"cannot inspect linked capability: {file}")
        original = (await file.read_bytes()).decode("utf-8")
        lines = original.splitlines(keepends=True)
        pending = False
        old_sections = []
        new_sections = []
        for index, line in enumerate(lines):
            heading = line.rstrip("\r\n")
            if heading.startswith("## "):
                pending = heading == "## Pending changes"
            elif pending and heading.startswith("### "):
                if (
                    heading[4:] == old
                    if exact
                    else identity(heading[4:]) == identity(old)
                ):
                    old_sections.append(index)
                if identity(heading[4:]) == identity(new):
                    new_sections.append(index)
        if old_sections:
            if len(old_sections) != 1 or (
                new_sections and old_sections != new_sections
            ):
                raise ReconcileError(f"ambiguous pending capability section: {file}")
            index = old_sections[0]
            newline = lines[index][len(lines[index].rstrip("\r\n")) :]
            lines[index] = f"### {new}{newline}"
            for position in range(index + 1, len(lines)):
                if lines[position].startswith(("## ", "### ")):
                    break
                lines[position] = _rename_document_references(lines[position], old, new)
            updates[file] = (original, "".join(lines))
    context_file = anyio.Path(paths.context)
    if await context_file.is_symlink():
        raise ReconcileError(f"cannot inspect linked context: {context_file}")
    if await context_file.exists():
        original = await context_file.read_text()
        context = json.loads(original)
        if not isinstance(context, dict):
            raise ReconcileError(f"invalid context: {context_file}")
        changed_context = False
        for section in ("todos", "milestones"):
            items = context.get(section, [])
            if not isinstance(items, list):
                raise ReconcileError(
                    f"invalid context section {section}: {context_file}"
                )
            for item in items:
                if isinstance(item, dict) and item.get("change") == old:
                    item["change"] = new
                    changed_context = True
        if changed_context:
            updates[context_file] = (original, json.dumps(context, indent=2) + "\n")
    return updates


async def _live_status_updates(
    changes: anyio.Path, old: str, new: str
) -> dict[anyio.Path, tuple[str, str]]:
    updates: dict[anyio.Path, tuple[str, str]] = {}
    async for entry in changes.iterdir():
        if entry.name.startswith(".") or not await entry.is_dir():
            continue
        if await entry.is_symlink() or await entry.is_junction():
            raise ReconcileError(f"cannot inspect linked change directory: {entry}")
        file = entry / "status.json"
        if await file.is_symlink():
            raise ReconcileError(f"cannot update linked status: {file}")
        try:
            original = await file.read_text()
        except FileNotFoundError:
            if await (entry / ".paused.json").is_file():
                continue
            raise ReconcileError(f"cannot inspect active references: {file}") from None
        status = json.loads(original)
        if not isinstance(status, dict):
            raise ReconcileError(f"invalid active status: {file}")
        changed = False
        dependencies = status.get("dependencies", [])
        if not isinstance(dependencies, list) or not all(
            isinstance(value, str) for value in dependencies
        ):
            raise ReconcileError(f"invalid active dependencies: {file}")
        for index, value in enumerate(dependencies):
            if identity(value) == identity(old):
                dependencies[index] = new
                changed = True
        relationships = status.get("relationships", [])
        if not isinstance(relationships, list) or not all(
            isinstance(value, dict) for value in relationships
        ):
            raise ReconcileError(f"invalid active relationships: {file}")
        for value in relationships:
            name = value.get("change")
            if not isinstance(name, str) or not name:
                raise ReconcileError(f"invalid active relationship: {file}")
            if isinstance(name, str) and identity(name) == identity(old):
                value["change"] = new
                changed = True
        if changed:
            updates[file] = (original, json.dumps(status, indent=2) + "\n")
    return updates


async def _guard_shared_reference_updates(
    paths: SpeclePaths,
    source: anyio.Path,
    updates: dict[anyio.Path, tuple[str, str]],
    *,
    expected_owner: str | None = None,
) -> None:
    """Do not mutate another project's active changes as a rename side effect."""
    try:
        if expected_owner is None:
            source_status = json.loads(await (source / "status.json").read_text())
            owner = source_status["project"]
        else:
            owner = expected_owner
        root = anyio.Path(paths.changes)
        checked: set[str] = set()
        for file in updates:
            try:
                relative = file.relative_to(root)
            except ValueError:
                continue
            if len(relative.parts) < 2 or relative.parts[0] in checked:
                continue
            checked.add(relative.parts[0])
            status = json.loads(
                await (root / relative.parts[0] / "status.json").read_text()
            )
            if not isinstance(status, dict) or status.get("project") != owner:
                raise ReconcileError(
                    f"rename would modify another project or unresolved ownership: {relative.parts[0]}"
                )
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        if isinstance(error, ReconcileError):
            raise
        raise ReconcileError(
            f"cannot check ownership of rename references: {error}"
        ) from error


async def _git_worktrees(workspace: Path) -> set[Path]:
    worktrees = {workspace}
    try:
        result = await anyio.run_process(
            [
                "git",
                "--no-optional-locks",
                "-C",
                str(workspace),
                "worktree",
                "list",
                "--porcelain",
                "-z",
            ],
            check=False,
        )
    except FileNotFoundError as error:
        if await (anyio.Path(workspace) / ".git").exists():
            raise ReconcileError("cannot inspect Git worktrees without Git") from error
        return worktrees
    if result.returncode == 0:
        for field in result.stdout.split(b"\0"):
            if field.startswith(b"worktree "):
                worktrees.add(Path(field.removeprefix(b"worktree ").decode()))
    elif await (anyio.Path(workspace) / ".git").exists():
        raise ReconcileError("cannot inspect registered Git worktrees")
    return worktrees


async def _matches_git_blob(
    root: Path, tree: str, relative: str, content: bytes
) -> bool:
    saved = await anyio.run_process(
        [
            "git",
            "-C",
            str(root),
            "rev-parse",
            "--verify",
            "--quiet",
            "--end-of-options",
            f"{tree}:{relative}",
        ],
        check=False,
    )
    if saved.returncode:
        return False
    current = await anyio.run_process(
        ["git", "-C", str(root), "hash-object", f"--path={relative}", "--stdin"],
        input=content,
        check=False,
    )
    return current.returncode == 0 and current.stdout.strip() == saved.stdout.strip()


async def _stash_changed_path(root: Path, ref: str, relative: str) -> bool:
    changed = await anyio.run_process(
        [
            "git",
            "-C",
            str(root),
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            f"{ref}^1",
            ref,
            "--",
            f":(literal){relative}",
        ],
        check=False,
    )
    if changed.returncode:
        raise ReconcileError(f"cannot inspect protected changes: {ref}")
    if changed.stdout:
        return True
    untracked = await anyio.run_process(
        ["git", "-C", str(root), "cat-file", "-e", f"{ref}^3:{relative}"],
        check=False,
    )
    return untracked.returncode == 0


async def _stash_deleted_paths(root: Path, ref: str, prefix: str) -> list[str]:
    result = await anyio.run_process(
        [
            "git",
            "-C",
            str(root),
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            "--diff-filter=D",
            f"{ref}^1",
            ref,
            "--",
            f":(literal){prefix}",
        ],
        check=False,
    )
    if result.returncode:
        raise ReconcileError(f"cannot inspect protected deletions: {ref}")
    try:
        return [name.decode("utf-8") for name in result.stdout.split(b"\0") if name]
    except UnicodeDecodeError as error:
        raise ReconcileError("cannot inspect a non-UTF-8 deleted path") from error


async def _matches_git_checkout(
    root: Path,
    tree: str,
    relative: str,
    content: bytes,
    renames: list[dict[str, str]],
) -> bool:
    saved = await anyio.run_process(
        [
            "git",
            "-C",
            str(root),
            "cat-file",
            "--filters",
            f"--path={relative}",
            f"{tree}:{relative}",
        ],
        check=False,
    )
    if saved.returncode:
        return False
    baseline = saved.stdout
    if baseline == content:
        return True
    try:
        text = baseline.decode("utf-8")
        if relative.endswith(".md"):
            for item in renames:
                text = _legacy_recovery_references(text, item["old"], item["new"])
        elif relative.endswith("/status.json"):
            value = json.loads(text)
            if not isinstance(value, dict):
                return False
            for item in renames:
                changed = False
                dependencies = value.get("dependencies", [])
                if isinstance(dependencies, list):
                    for index, dependency in enumerate(dependencies):
                        if isinstance(dependency, str) and identity(
                            dependency
                        ) == identity(item["old"]):
                            dependencies[index] = item["new"]
                            changed = True
                relationships = value.get("relationships", [])
                if isinstance(relationships, list):
                    for relation in relationships:
                        if (
                            isinstance(relation, dict)
                            and isinstance(relation.get("change"), str)
                            and identity(relation["change"]) == identity(item["old"])
                        ):
                            relation["change"] = item["new"]
                            changed = True
                if changed:
                    text = json.dumps(value, indent=2) + "\n"
        return text.encode("utf-8") == content
    except (UnicodeError, ValueError):
        return False


async def recover_pause_renames(
    workspace: Path, name: str, *, apply: bool, confirm_path_ownership: bool = False
) -> None:
    """Reconcile registered names after a protected ref has been applied.

    Keep the marker and ref until the caller completes the rest of recovery.
    Each move is restartable, and an independently changed destination is never
    replaced without an explicit resolution.
    """
    if not is_change_name(name):
        raise ReconcileError("invalid change name")
    paths = await SpeclePaths.resolve(workspace)
    async with AsyncExitStack() as stack:
        try:
            with anyio.fail_after(30):
                for directory in (paths.archive, paths.capability, paths.changes):
                    await stack.enter_async_context(
                        collection_lock(Path(directory / ".lock"), exclusive=True)
                    )
                await stack.enter_async_context(
                    AsyncFileLock(
                        str(paths.root / ".projects.lock"),
                        run_in_executor=False,
                        preserve_lock_file=True,
                    )
                )
        except TimeoutError as error:
            raise ReconcileError("timed out acquiring recovery locks") from error
        await _recover_pause_renames_locked(
            workspace,
            name,
            paths,
            apply=apply,
            confirm_path_ownership=confirm_path_ownership,
        )


async def _recover_pause_renames_locked(
    workspace: Path,
    name: str,
    paths: SpeclePaths,
    *,
    apply: bool,
    confirm_path_ownership: bool,
) -> None:
    changes = anyio.Path(paths.changes)
    marker = changes / name / ".paused.json"
    if (
        await marker.is_symlink()
        or await (changes / name).is_symlink()
        or await (changes / name).is_junction()
    ):
        raise ReconcileError(f"cannot use linked pause marker: {marker}")
    value = json.loads(await marker.read_text())
    if not isinstance(value, dict) or value.get("spec") != name:
        raise ReconcileError(f"invalid pause marker: {marker}")
    ref = value.get("stash_ref")
    if not isinstance(ref, str) or not ref.startswith("refs/"):
        raise ReconcileError(f"invalid protected pause ref: {marker}")
    git_root = Path(str(value.get("worktree") or workspace))
    verified = await anyio.run_process(
        [
            "git",
            "-C",
            str(git_root),
            "rev-parse",
            "--verify",
            "--quiet",
            "--end-of-options",
            f"{ref}^2^{{commit}}",
        ],
        check=False,
    )
    if verified.returncode:
        raise ReconcileError(f"cannot verify protected pause ref: {ref}")
    pending = value.get("pending_renames", [])
    if not isinstance(pending, list) or not all(
        isinstance(item, dict)
        and set(item) == {"old", "new"}
        and all(
            isinstance(item[key], str) and is_change_name(item[key])
            for key in ("old", "new")
        )
        for item in pending
    ):
        raise ReconcileError(f"invalid pending pause renames: {marker}")
    recovery_state = value.get("rename_recovery")
    if recovery_state not in (None, "applying", "applied", "complete") or (
        recovery_state == "complete" and pending
    ):
        raise ReconcileError(f"invalid pause rename recovery state: {marker}")
    if recovery_state == "complete":
        return
    if not pending:
        raise ReconcileError(f"no pending pause renames: {marker}")
    shared = (
        await anyio.Path(paths.root).resolve()
        != await (anyio.Path(workspace) / ".specle").resolve()
        or await (
            anyio.Path(paths.root) / ".agents" / ".specle-shared-guidance"
        ).is_file()
    )
    if shared:
        from specle.project_registry import ProjectRegistryError, _read

        try:
            projects = await _read(anyio.Path(paths.root))
            worktrees = {
                str(await anyio.Path(item).resolve())
                for item in await _git_worktrees(workspace)
            }
            matches = [
                key
                for key, locations in projects.items()
                if worktrees.intersection(locations)
            ]
            if len(matches) != 1:
                raise ReconcileError(
                    "cannot resolve the current project's registration"
                )
            current_project = matches[0]
            for item in pending:
                for target_name in (item["old"], item["new"]):
                    target = changes / target_name
                    if target_name == name or not await target.is_dir():
                        continue
                    status = json.loads(await (target / "status.json").read_text())
                    if (
                        not isinstance(status, dict)
                        or status.get("project") != current_project
                    ):
                        raise ReconcileError(
                            f"recovery would affect another project or unresolved ownership: {target_name}"
                        )
        except (
            ProjectRegistryError,
            OSError,
            UnicodeError,
            json.JSONDecodeError,
        ) as error:
            raise ReconcileError(
                f"cannot check recovery project ownership: {error}"
            ) from error
    if apply:
        if recovery_state is not None:
            raise ReconcileError(
                "protected ref application already started; inspect recovery state"
            )
        for item in pending:
            source = changes / item["old"]
            if (
                await source.exists()
                or await source.is_symlink()
                or await source.is_junction()
            ):
                raise ReconcileError(
                    f"old change path is in use; resolve reused name before recovery: {source}"
                )
        value["rename_recovery"] = "applying"
        await replace_text(marker, json.dumps(value, indent=2) + "\n")
        result = await anyio.run_process(
            ["git", "-C", str(git_root), "stash", "apply", "--quiet", ref],
            check=False,
        )
        if result.returncode:
            raise ReconcileError(
                "protected ref application failed; inspect the worktree before resuming: "
                + result.stderr.decode(errors="replace").strip()
            )
        recovery_state = "applying"
    elif recovery_state not in ("applying", "applied"):
        raise ReconcileError(
            "protected ref application was not started by rename recovery"
        )
    elif recovery_state in ("applying", "applied") and not confirm_path_ownership:
        for item in pending:
            source = changes / item["old"]
            if (
                await source.exists()
                or await source.is_symlink()
                or await source.is_junction()
            ):
                raise ReconcileError(
                    f"confirm path ownership before resuming recovery: {source}"
                )
    if recovery_state != "applied":
        value["rename_recovery"] = "applied"
        await replace_text(marker, json.dumps(value, indent=2) + "\n")
    owner = name
    for item in reversed(pending):
        if owner == item["new"]:
            owner = item["old"]
    deletion_plan: list[tuple[anyio.Path, bytes]] = []
    original_owner = owner
    for index, item in enumerate(pending):
        old, new = item["old"], item["new"]
        owned = old == owner
        try:
            source_prefix = Path(changes / old).relative_to(git_root).as_posix() + "/"
        except ValueError:
            source_prefix = ""
        deleted = (
            await _stash_deleted_paths(git_root, ref, source_prefix)
            if source_prefix
            else []
        )
        if deleted and not owned and not confirm_path_ownership:
            raise ReconcileError(
                f"confirm ownership of another change's saved deletion: {old}"
            )
        final_name = new
        for later in pending[index + 1 :]:
            if later["old"] == final_name:
                final_name = later["new"]
        for saved_path in deleted:
            if not saved_path.startswith(source_prefix):
                raise ReconcileError(f"invalid protected deletion path: {saved_path}")
            record = changes / final_name
            destination = record / saved_path[len(source_prefix) :]
            parent = destination.parent
            while parent != changes:
                if await parent.is_symlink() or await parent.is_junction():
                    raise ReconcileError(f"linked recovery directory: {parent}")
                parent = parent.parent
            if await destination.is_symlink() or await destination.is_junction():
                raise ReconcileError(f"linked recovery destination: {destination}")
            if await destination.exists():
                if not await destination.is_file():
                    raise ReconcileError(
                        f"recovery destination is not a file: {destination}"
                    )
                content = await destination.read_bytes()
                if not await _matches_git_checkout(
                    git_root, "HEAD", saved_path, content, pending
                ):
                    raise ReconcileError(f"recovery destination changed: {destination}")
                deletion_plan.append((destination, content))
        if owned:
            owner = new
    owner = original_owner
    prior: list[dict[str, str]] = []
    for item in pending:
        old, new = item["old"], item["new"]
        source, target = changes / old, changes / new
        owned = old == owner
        if (
            await source.is_symlink()
            or await target.is_symlink()
            or await source.is_junction()
            or await target.is_junction()
        ):
            raise ReconcileError("cannot recover a rename through a linked record")
        moves: list[tuple[anyio.Path, anyio.Path]] = []
        if await source.is_dir():
            if not owned and not confirm_path_ownership:
                raise ReconcileError(
                    f"confirm ownership of another change's saved record before recovery: {source}"
                )
            if await (source / ".paused.json").exists():
                raise ReconcileError(f"recovery source has a pause marker: {source}")
            async for file in source.rglob("*"):
                if await file.is_symlink() or await file.is_junction():
                    raise ReconcileError(f"cannot recover linked saved work: {file}")
                if await file.is_dir():
                    continue
                destination = target / file.relative_to(source)
                parent = destination.parent
                while parent != target:
                    if await parent.is_symlink() or await parent.is_junction():
                        raise ReconcileError(f"linked recovery directory: {parent}")
                    parent = parent.parent
                try:
                    relative = Path(file).relative_to(git_root).as_posix()
                except ValueError:
                    raise ReconcileError(
                        f"saved record is outside its worktree: {file}"
                    ) from None
                saved_paths = [relative]
                original_path = relative
                for previous in reversed(prior):
                    prefix = f".specle/changes/{previous['new']}/"
                    if original_path.startswith(prefix):
                        original_path = (
                            f".specle/changes/{previous['old']}/"
                            + original_path[len(prefix) :]
                        )
                        saved_paths.append(original_path)
                content = await file.read_bytes()
                known = False
                for saved_path in saved_paths:
                    if not await _stash_changed_path(git_root, ref, saved_path):
                        continue
                    for tree in (f"{ref}^3", ref):
                        if await _matches_git_blob(git_root, tree, saved_path, content):
                            known = True
                            break
                    if known:
                        break
                if not known:
                    raise ReconcileError(
                        f"recovery source contains changed or unrelated work: {file}"
                    )
                if await destination.is_symlink() or await destination.is_junction():
                    raise ReconcileError(f"linked recovery destination: {destination}")
                if await destination.exists():
                    if not await destination.is_file():
                        raise ReconcileError(
                            f"recovery destination is not a file: {destination}"
                        )
                    existing = await destination.read_bytes()
                    if existing != await file.read_bytes():
                        matches_baseline = False
                        for saved_path in saved_paths:
                            if await _matches_git_checkout(
                                git_root, "HEAD", saved_path, existing, [*prior, item]
                            ):
                                matches_baseline = True
                                break
                        if not matches_baseline:
                            raise ReconcileError(
                                f"recovery destination changed: {destination}"
                            )
                moves.append((file, destination))
        for file, destination in moves:
            await destination.parent.mkdir(parents=True, exist_ok=True)
            await file.replace(destination)
        if await source.is_dir():
            directories = []
            async for directory in source.rglob("*"):
                if await directory.is_dir():
                    directories.append(directory)
            for directory in sorted(
                directories, key=lambda p: len(p.parts), reverse=True
            ):
                await directory.rmdir()
            await source.rmdir()
        prior.append(item)
        if owned:
            owner = new
    for destination, content in deletion_plan:
        if await destination.is_symlink() or not await destination.is_file():
            raise ReconcileError(f"recovery destination changed: {destination}")
        if await destination.read_bytes() != content:
            raise ReconcileError(f"recovery destination changed: {destination}")
        await destination.unlink()
    for item in pending:
        old, new = item["old"], item["new"]
        updates = await _live_status_updates(changes, old, new)
        async for directory in changes.iterdir():
            if directory.name.startswith(".") or not await directory.is_dir():
                continue
            async for file in directory.glob("*.md"):
                original = (await file.read_bytes()).decode("utf-8")
                updated = _legacy_recovery_references(original, old, new)
                if updated != original:
                    updates[file] = (original, updated)
        async for file in anyio.Path(paths.capability).glob("*.md"):
            original = (await file.read_bytes()).decode("utf-8")
            lines = original.splitlines(keepends=True)
            in_pending = False
            old_sections: list[int] = []
            new_sections: list[int] = []
            for index, line in enumerate(lines):
                heading = line.rstrip("\r\n")
                if heading.startswith("## "):
                    in_pending = heading == "## Pending changes"
                elif in_pending and heading.startswith("### "):
                    if identity(heading[4:]) == identity(old):
                        old_sections.append(index)
                    if identity(heading[4:]) == identity(new):
                        new_sections.append(index)
            if old_sections:
                if len(old_sections) != 1 or new_sections:
                    raise ReconcileError(
                        f"ambiguous pending capability section: {file}"
                    )
                index = old_sections[0]
                newline = lines[index][len(lines[index].rstrip("\r\n")) :]
                lines[index] = f"### {new}{newline}"
                for position in range(index + 1, len(lines)):
                    if lines[position].startswith(("## ", "### ")):
                        break
                    lines[position] = _legacy_recovery_references(
                        lines[position], old, new
                    )
                updates[file] = (original, "".join(lines))
        if shared:
            await _guard_shared_reference_updates(
                paths, changes / name, updates, expected_owner=current_project
            )
        for file, (_, updated) in updates.items():
            if await file.is_symlink():
                raise ReconcileError(f"cannot update linked reference: {file}")
            await replace_text(file, updated)
            if file.name == "status.json":
                await record_cache.invalidate(workspace, file.parent.name)
        await record_cache.invalidate(workspace, old)
        await record_cache.invalidate(workspace, new)
    if pending:
        value.pop("pending_renames", None)
        value["rename_recovery"] = "complete"
        await replace_text(marker, json.dumps(value, indent=2) + "\n")
        await record_cache.invalidate(workspace, name)


async def _preflight_rename(
    workspace: Path,
    paths: SpeclePaths,
    source: anyio.Path,
    known_worktrees: set[Path],
    sessions: anyio.Path,
) -> bool:
    marker = source / ".paused.json"
    if await marker.exists() or await marker.is_symlink():
        raise ReconcileError(f"cannot rename paused change: {source.name}")
    shared = (
        await anyio.Path(paths.root).resolve()
        != await (anyio.Path(workspace) / ".specle").resolve()
        or await (
            anyio.Path(paths.root) / ".agents" / ".specle-shared-guidance"
        ).is_file()
    )
    if shared:
        worktrees = set(known_worktrees)
        from specle.project_registry import ProjectRegistryError, _read

        try:
            projects = await _read(anyio.Path(paths.root))
            for project, checkouts in projects.items():
                for checkout in checkouts:
                    directory = anyio.Path(checkout)
                    if not await directory.is_dir():
                        raise ReconcileError(
                            f"registered project {project} checkout unavailable: {checkout}"
                        )
                    result = await anyio.run_process(
                        [
                            "git",
                            "-C",
                            checkout,
                            "worktree",
                            "list",
                            "--porcelain",
                            "-z",
                        ],
                        check=False,
                    )
                    if result.returncode:
                        raise ReconcileError(
                            f"cannot inspect worktrees for project {project}: {checkout}"
                        )
                    for field in result.stdout.split(b"\0"):
                        if field.startswith(b"worktree "):
                            found = Path(field[9:].decode())
                            if not await anyio.Path(found).is_dir():
                                raise ReconcileError(
                                    f"project {project} worktree unavailable: {found}"
                                )
                            worktrees.add(found)
        except (ProjectRegistryError, OSError, UnicodeError) as error:
            raise ReconcileError(
                f"cannot inspect registered projects: {error}"
            ) from error
        if await sessions.is_dir():
            async for file in sessions.glob("*.json"):
                if await file.is_symlink():
                    raise ReconcileError(f"cannot inspect linked session: {file}")
                session = json.loads(await file.read_text())
                if not isinstance(session, dict) or session.get("spec") != file.stem:
                    raise ReconcileError(f"invalid session association: {file}")
                worktree = session.get("worktree")
                if not isinstance(worktree, str) or not Path(worktree).is_absolute():
                    raise ReconcileError(f"invalid session worktree: {file}")
                if not await anyio.Path(worktree).is_dir():
                    raise ReconcileError(f"session worktree is unavailable: {worktree}")
                worktrees.add(Path(worktree))
        for worktree in worktrees:
            local = anyio.Path(worktree) / ".specle"
            if (
                await local.is_symlink()
                or await local.is_junction()
                or await local.exists()
            ) and not await local.is_dir():
                raise ReconcileError(f"cannot inspect selector directory: {local}")
            for name in ("current-change", "current-sidecars"):
                selector = local / name
                try:
                    selected = (await read_regular_text(selector)).splitlines()
                except FileNotFoundError:
                    if await selector.is_symlink() or await selector.is_junction():
                        raise ReconcileError(
                            f"cannot inspect selector: {selector}"
                        ) from None
                    continue
                except (OSError, UnicodeError) as error:
                    raise ReconcileError(
                        f"cannot inspect selector {selector}: {error}"
                    ) from error
                if any(identity(value) == identity(source.name) for value in selected):
                    raise ReconcileError(f"change is selected in worktree: {worktree}")
        if not projects:
            raise ReconcileError(
                "cannot establish shared rename safety: no projects are registered"
            )
        caller_locations = {
            str(await anyio.Path(item).resolve()) for item in known_worktrees
        }
        owners = [
            name
            for name, checkouts in projects.items()
            if caller_locations.intersection(checkouts)
        ]
        if len(owners) != 1:
            raise ReconcileError("cannot resolve the current project's registration")
        try:
            status = json.loads(await (source / "status.json").read_text())
        except (OSError, UnicodeError, ValueError) as error:
            raise ReconcileError(
                f"cannot read change project: {source.name}"
            ) from error
        if not isinstance(status, dict) or status.get("project") not in projects:
            raise ReconcileError(
                f"change project ownership is unresolved: {source.name}"
            )
        if status["project"] != owners[0]:
            raise ReconcileError(
                f"change belongs to project {status['project']}, not {owners[0]}"
            )
    return shared


async def _check_rename_lock(path: Path) -> None:
    lock = anyio.Path(path)
    if await lock.is_symlink() or await lock.is_junction():
        raise ReconcileError(f"cannot use linked rename lock: {path}")


async def _finish_rename_updates(
    workspace: Path,
    paths: SpeclePaths,
    source: anyio.Path,
    target: anyio.Path,
    updates: dict[anyio.Path, tuple[str, str]],
    *,
    update_session: bool,
) -> None:
    """Apply follow-up updates after rename, with one bounded lock at a time."""
    groups: dict[str, list[tuple[anyio.Path, str, str]]] = {
        "changes": [],
        "capability": [],
        "context": [],
    }
    for file, (original, updated) in updates.items():
        try:
            relative = file.relative_to(source)
        except ValueError:
            destination = file
        else:
            destination = target / relative
        if file == anyio.Path(paths.context):
            group = "context"
        elif file.parent == anyio.Path(paths.capability):
            group = "capability"
        else:
            group = "changes"
        groups[group].append((destination, original, updated))
    for group, files in groups.items():
        if not files:
            continue
        lock = (
            Path(paths.root / "context.lock")
            if group == "context"
            else Path(getattr(paths, group) / ".lock")
        )
        await _check_rename_lock(lock)
        async with collection_lock(lock, exclusive=True):
            for file, original, updated in files:
                if await file.is_symlink() or await file.is_junction():
                    raise ReconcileError(f"cannot update linked reference: {file}")
                if await file.read_text() != original:
                    raise ReconcileError(f"reference changed after rename: {file}")
                await replace_text(file, updated)
                if file.name == "status.json":
                    await record_cache.invalidate(workspace, file.parent.name)
    sessions = anyio.Path(paths.root) / "sessions"
    if update_session and await sessions.is_dir():
        await _check_rename_lock(Path(sessions / ".lock"))
        async with AsyncFileLock(
            str(sessions / ".lock"), run_in_executor=False, preserve_lock_file=True
        ):
            old_session = sessions / f"{source.name}.json"
            new_session = sessions / f"{target.name}.json"
            if await old_session.exists() or await old_session.is_symlink():
                if (
                    await old_session.is_symlink()
                    or await new_session.exists()
                    or await new_session.is_symlink()
                ):
                    raise ReconcileError(
                        "new session association already exists or is linked"
                    )
                value = json.loads(await old_session.read_text())
                if not isinstance(value, dict) or value.get("spec") != source.name:
                    raise ReconcileError(f"invalid session association: {old_session}")
                value["spec"] = target.name
                value["revision"] = uuid4().hex
                await replace_text(old_session, json.dumps(value, indent=2) + "\n")
                await old_session.rename(new_session)


async def rename_change(
    workspace: Path, old: str, new: str, *, location: str | None = None
) -> None:
    """Rename one record, then update its live references in separate phases."""
    if not is_change_name(new):
        raise ReconcileError("invalid new change name")
    paths = await SpeclePaths.resolve(workspace)
    known_worktrees = await _git_worktrees(workspace)
    changes, archive = anyio.Path(paths.changes), anyio.Path(paths.archive)
    capability = anyio.Path(paths.capability)
    for directory in (changes, archive, capability):
        if await directory.is_symlink() or await directory.is_junction():
            raise ReconcileError(
                f"cannot rename through a linked collection: {directory}"
            )
        await directory.mkdir(parents=True, exist_ok=True)
    sessions = anyio.Path(paths.root) / "sessions"
    if await sessions.is_symlink() or await sessions.is_junction():
        raise ReconcileError(
            f"cannot rename through a linked session directory: {sessions}"
        )
    active, archived = (
        await _matches(paths.changes, old),
        await _matches(paths.archive, old),
    )
    candidates = (
        active
        if location == "active"
        else archived
        if location == "archive"
        else active + archived
    )
    if len(candidates) != 1:
        if len(active) + len(archived) > 1 and location is None:
            raise ReconcileError("ambiguous change name; specify --active or --archive")
        raise ReconcileError("change not found or name is ambiguous")
    source = candidates[0]
    if await source.is_symlink() or await source.is_junction():
        raise ReconcileError(f"cannot rename a linked change record: {source}")
    shared = await _preflight_rename(
        workspace, paths, source, known_worktrees, sessions
    )
    if source.name == new:
        raise ReconcileError("new change name is unchanged")
    existing = await _matches(paths.changes, new) + await _matches(paths.archive, new)
    if any(entry != source for entry in existing):
        raise ReconcileError("new change name already exists")
    target = source.parent / new
    is_active = source.parent == changes
    updates: dict[anyio.Path, tuple[str, str]] = {}
    if is_active:
        updates = await _live_status_updates(changes, source.name, new)
        updates.update(await _extra_live_updates(paths, source.name, new))
        if shared:
            await _guard_shared_reference_updates(paths, source, updates)
        else:
            worktrees = set(known_worktrees)
            if await sessions.is_dir():
                async for file in sessions.glob("*.json"):
                    if await file.is_symlink():
                        raise ReconcileError(
                            f"cannot inspect linked session association: {file}"
                        )
                    session = json.loads(await file.read_text())
                    if (
                        not isinstance(session, dict)
                        or session.get("spec") != file.stem
                    ):
                        raise ReconcileError(f"invalid session association: {file}")
                    worktree = session.get("worktree")
                    if (
                        not isinstance(worktree, str)
                        or not Path(worktree).is_absolute()
                    ):
                        raise ReconcileError(f"invalid session worktree: {file}")
                    worktrees.add(Path(worktree))
            for worktree in worktrees:
                binding = anyio.Path(worktree) / ".specle" / "specle.dir"
                try:
                    raw_binding = (await binding.read_text()).strip()
                except FileNotFoundError:
                    raw_binding = ""
                if raw_binding:
                    control = anyio.Path(raw_binding)
                    if not control.is_absolute():
                        control = anyio.Path(worktree) / control
                    if (
                        await control.resolve()
                        != await anyio.Path(paths.root).resolve()
                    ):
                        raise ReconcileError(
                            f"session worktree uses a different control directory: {worktree}"
                        )
                elif worktree not in known_worktrees:
                    continue
                for selector in (
                    worktree / ".specle" / "current-change",
                    worktree / ".specle" / "current-sidecars",
                ):
                    file = anyio.Path(selector)
                    try:
                        original = await file.read_text()
                    except FileNotFoundError:
                        continue
                    lines = original.splitlines()
                    if any(identity(line) == identity(source.name) for line in lines):
                        updated = "\n".join(
                            new if identity(line) == identity(source.name) else line
                            for line in lines
                        )
                        updates[file] = (
                            original,
                            updated + ("\n" if original.endswith("\n") else ""),
                        )
        reservation = source / ".reservation.json"
        if await reservation.exists() or await reservation.is_symlink():
            if await reservation.is_symlink():
                raise ReconcileError(f"invalid reservation: {reservation}")
            original = await reservation.read_text()
            value = json.loads(original)
            if (
                not isinstance(value, dict)
                or value.get("spec") != source.name
                or not isinstance(value.get("owner"), dict)
                or not isinstance(value["owner"].get("id"), str)
                or not value["owner"]["id"]
                or not isinstance(value.get("participants"), list)
                or not isinstance(value.get("created_at"), (int, float))
                or isinstance(value["created_at"], bool)
            ):
                raise ReconcileError(f"invalid reservation: {reservation}")
            value["spec"] = new
            updates[reservation] = (original, json.dumps(value, indent=2) + "\n")
        for file in updates:
            if await file.is_symlink():
                raise ReconcileError(f"cannot update linked reference: {file}")
        old_session, new_session = (
            sessions / f"{source.name}.json",
            sessions / f"{new}.json",
        )
        if await old_session.exists() and (
            await new_session.exists() or await new_session.is_symlink()
        ):
            raise ReconcileError("new session association already exists")
    lock = Path(source.parent / ".lock")
    await _check_rename_lock(lock)
    async with collection_lock(lock, exclusive=True):
        if (
            not await source.is_dir()
            or await target.exists()
            or await target.is_symlink()
        ):
            raise ReconcileError("change changed or new change name already exists")
        await source.rename(target)
    await record_cache.invalidate(workspace, source.name)
    await record_cache.invalidate(workspace, new)
    try:
        await _finish_rename_updates(
            workspace, paths, source, target, updates, update_session=is_active
        )
    except (OSError, ValueError, ReconcileError) as error:
        raise ReconcileError(
            f"renamed {old} to {new}, but follow-up updates are incomplete: {error}"
        ) from error
