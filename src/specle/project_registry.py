"""Durable project membership and checkout locations in a control directory."""

import json
from pathlib import Path

import anyio
from filelock import AsyncFileLock

from specle.file_writing import replace_text


class ProjectRegistryError(ValueError):
    """Project membership cannot be established safely."""


class _MissingSavedStatus(ProjectRegistryError):
    """A verified legacy pause has no saved status record."""


def _valid_name(name: object) -> bool:
    return (
        isinstance(name, str)
        and bool(name.strip())
        and name == name.strip()
        and not any(char in name for char in ("/", "\\", "\0"))
    )


async def _read(root: anyio.Path) -> dict[str, list[str]]:
    file = root / ".projects.json"
    try:
        data = json.loads(await file.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, ValueError) as error:
        raise ProjectRegistryError(f"cannot read project registry: {error}") from error
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ProjectRegistryError(f"invalid project registry: {file}")
    projects = data.get("projects")
    if not isinstance(projects, dict):
        raise ProjectRegistryError(f"invalid project registry: {file}")
    result: dict[str, list[str]] = {}
    seen: set[str] = set()
    for name, locations in projects.items():
        if (
            not _valid_name(name)
            or not isinstance(locations, list)
            or not locations
            or any(
                not isinstance(item, str) or not Path(item).is_absolute()
                for item in locations
            )
            or len(set(locations)) != len(locations)
            or seen.intersection(locations)
        ):
            raise ProjectRegistryError(f"invalid project registration: {name}")
        seen.update(locations)
        result[name] = sorted(locations)
    return result


async def list_projects(control: Path) -> dict[str, list[str]]:
    """Return a consistent snapshot without deriving projects from sessions."""
    root = anyio.Path(control)
    if not await root.is_dir():
        raise ProjectRegistryError(f"control directory unavailable: {control}")
    async with AsyncFileLock(
        str(root / ".projects.lock"), run_in_executor=False, preserve_lock_file=True
    ):
        return dict(sorted((await _read(root)).items()))


async def check_project(control: Path, name: str, checkout: Path) -> None:
    """Check whether registration would conflict without publishing membership."""
    if not _valid_name(name) or not checkout.is_absolute():
        raise ProjectRegistryError("invalid project name or checkout")
    root = anyio.Path(control)
    if not await root.exists():
        return
    projects = await list_projects(control)
    location = str(await anyio.Path(checkout).resolve())
    if any(location in paths and key != name for key, paths in projects.items()):
        raise ProjectRegistryError(
            f"checkout already belongs to another project: {location}"
        )
    if name in projects and location not in projects[name]:
        raise ProjectRegistryError(
            f"project name already has a different checkout: {name}"
        )


async def register_project(
    control: Path,
    name: str,
    checkout: Path,
) -> None:
    """Register a project without implicitly combining unrelated checkouts."""
    if not _valid_name(name) or not checkout.is_absolute():
        raise ProjectRegistryError("invalid project name or checkout")
    root = anyio.Path(control)
    if not await root.is_dir():
        raise ProjectRegistryError(f"control directory unavailable: {control}")
    location = str(await anyio.Path(checkout).resolve())
    async with AsyncFileLock(
        str(root / ".projects.lock"), run_in_executor=False, preserve_lock_file=True
    ):
        projects = await _read(root)
        if any(location in paths and key != name for key, paths in projects.items()):
            raise ProjectRegistryError(
                f"checkout already belongs to another project: {location}"
            )
        locations = projects.get(name, [])
        if locations and location not in locations:
            raise ProjectRegistryError(
                f"project name already has a different checkout: {name}"
            )
        if location not in locations:
            projects[name] = sorted([*locations, location])
            await replace_text(
                root / ".projects.json",
                json.dumps({"version": 1, "projects": projects}, indent=2) + "\n",
            )


async def lookup_project(control: Path, worktree: Path) -> str | None:
    """Find a registered checkout without inferring its key from its name."""
    return await _lookup_in_projects(await list_projects(control), worktree)


async def _lookup_in_projects(
    projects: dict[str, list[str]], worktree: Path
) -> str | None:
    target = await anyio.Path(worktree).resolve()
    if not await target.is_dir():
        raise ProjectRegistryError(f"project checkout unavailable: {worktree}")
    locations = {str(target)}
    if await target.is_dir():
        try:
            result = await anyio.run_process(
                ["git", "-C", str(target), "worktree", "list", "--porcelain", "-z"],
                check=False,
            )
        except FileNotFoundError as error:
            if await (target / ".git").exists():
                raise ProjectRegistryError(
                    "cannot inspect project worktrees without Git"
                ) from error
        else:
            if result.returncode == 0:
                for field in result.stdout.split(b"\0"):
                    if field.startswith(b"worktree "):
                        candidate = anyio.Path(field[9:].decode())
                        locations.add(str(await candidate.resolve()))
    matches = [
        name for name, entries in projects.items() if locations.intersection(entries)
    ]
    if len(matches) > 1:
        raise ProjectRegistryError(
            f"cannot unambiguously resolve project for {worktree}"
        )
    return matches[0] if matches else None


async def resolve_project(control: Path, worktree: Path) -> str:
    """Resolve a checkout using registered locations, independently of sessions."""
    project = await lookup_project(control, worktree)
    if project is None:
        raise ProjectRegistryError(
            f"cannot unambiguously resolve project for {worktree}"
        )
    return project


async def primary_checkout(worktree: Path) -> Path:
    """Return the primary Git worktree, or the supplied non-Git location."""
    try:
        result = await anyio.run_process(
            ["git", "-C", str(worktree), "worktree", "list", "--porcelain", "-z"],
            check=False,
        )
    except FileNotFoundError:
        if await (anyio.Path(worktree) / ".git").exists():
            raise ProjectRegistryError(
                "cannot inspect project worktrees without Git"
            ) from None
        return Path(await anyio.Path(worktree).resolve())
    first = result.stdout.split(b"\0", 1)[0]
    if result.returncode == 0 and first.startswith(b"worktree "):
        return Path(await anyio.Path(first[9:].decode()).resolve())
    return Path(await anyio.Path(worktree).resolve())


async def resolve_owner(
    control: Path, record: dict[str, object], *, local_project: str | None
) -> str:
    """Resolve a record's owner without guessing in a shared control directory."""
    value = record.get("project")
    if value is None and local_project is not None:
        return local_project
    if not _valid_name(value):
        raise ProjectRegistryError("change project ownership is unresolved")
    assert isinstance(value, str)
    if local_project is not None and value == local_project:
        return value
    if value not in await list_projects(control):
        raise ProjectRegistryError(f"change project ownership is unregistered: {value}")
    return value


async def require_change_owner(workspace: Path, directory: Path) -> None:
    """Reject a change mutation when its project is not the caller's project."""
    from specle.paths import SpeclePaths, project_name
    from specle.session_registry import _project_owned

    paths = await SpeclePaths.resolve(workspace)
    local = await _project_owned(workspace, anyio.Path(paths.root))
    registered = await lookup_project(paths.root, workspace)
    current = registered or (await project_name(workspace) if local else None)
    if current is None:
        raise ProjectRegistryError(f"current project is not registered: {workspace}")
    try:
        status = json.loads(await (anyio.Path(directory) / "status.json").read_text())
    except FileNotFoundError:
        try:
            status = await _saved_status(workspace, directory)
        except _MissingSavedStatus:
            if not local:
                raise
            try:
                marker = json.loads(
                    await (anyio.Path(directory) / ".paused.json").read_text()
                )
            except (OSError, UnicodeError, ValueError) as error:
                raise ProjectRegistryError(
                    f"cannot read change ownership: {directory}"
                ) from error
            if (
                not isinstance(marker, dict)
                or marker.get("spec") != directory.name
                or not isinstance(marker.get("stash_ref"), str)
            ):
                raise ProjectRegistryError(
                    f"cannot read change ownership: {directory}"
                ) from None
            status = {}
    except (OSError, UnicodeError, ValueError) as error:
        raise ProjectRegistryError(
            f"cannot read change ownership: {directory}"
        ) from error
    if not isinstance(status, dict):
        raise ProjectRegistryError(f"cannot read change ownership: {directory}")
    owner = await resolve_owner(
        paths.root, status, local_project=current if local else None
    )
    if owner != current:
        raise ProjectRegistryError(
            f"change belongs to project {owner}, not {current}: {directory.name}"
        )
    marker_path = anyio.Path(directory) / ".paused.json"
    if await marker_path.exists():
        try:
            marker = json.loads(await marker_path.read_text())
            if not isinstance(marker, dict):
                raise TypeError("invalid pause marker")
            saved = marker.get("saved_status")
            if not isinstance(saved, dict) and isinstance(marker.get("stash_ref"), str):
                try:
                    saved = await _saved_status(workspace, directory)
                except _MissingSavedStatus:
                    saved = None
            if isinstance(saved, dict):
                saved_owner = await resolve_owner(
                    paths.root, saved, local_project=current if local else None
                )
                if saved_owner != current:
                    raise ProjectRegistryError(
                        f"change belongs to project {saved_owner}, not {current}: {directory.name}"
                    )
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError) as error:
            raise ProjectRegistryError(
                f"cannot read paused change ownership: {directory}"
            ) from error


async def _saved_status(workspace: Path, directory: Path) -> object:
    """Read ownership evidence in a paused record or its protected Git ref."""
    try:
        marker = json.loads(await (anyio.Path(directory) / ".paused.json").read_text())
        if not isinstance(marker, dict):
            raise TypeError("invalid pause marker")
        if isinstance(marker.get("saved_status"), dict):
            return marker["saved_status"]
        ref = marker.get("stash_ref")
        if not isinstance(ref, str) or not ref.startswith("refs/"):
            raise ValueError("missing protected ref")
        name = directory.name
        for item in reversed(marker.get("pending_renames", [])):
            if not isinstance(item, dict):
                raise TypeError("invalid pending rename")
            if item.get("new") == name and isinstance(item.get("old"), str):
                name = item["old"]
        repo = Path(str(marker.get("worktree") or workspace))
        relative = f".specle/changes/{name}/status.json"
        verified = await anyio.run_process(
            [
                "git",
                "--no-optional-locks",
                "-C",
                str(repo),
                "rev-parse",
                "--verify",
                ref,
            ],
            check=False,
        )
        if verified.returncode:
            raise ValueError("protected ref is unavailable")
        for tree in (f"{ref}^3", ref, str(marker.get("head") or "HEAD")):
            result = await anyio.run_process(
                [
                    "git",
                    "--no-optional-locks",
                    "-C",
                    str(repo),
                    "show",
                    f"{tree}:{relative}",
                ],
                check=False,
            )
            if result.returncode == 0:
                return json.loads(result.stdout)
    except (OSError, UnicodeError, ValueError, TypeError) as error:
        raise ProjectRegistryError(
            f"cannot read change ownership: {directory}"
        ) from error
    raise _MissingSavedStatus(f"no saved status in protected ref: {directory}")


async def relocate_checkout(control: Path, name: str, old: Path, new: Path) -> None:
    """Replace a known location without changing its project key."""
    if not _valid_name(name) or not old.is_absolute() or not new.is_absolute():
        raise ProjectRegistryError("invalid project name or checkout")
    root = anyio.Path(control)
    old_path = str(await anyio.Path(old).resolve())
    new_path = str(await anyio.Path(new).resolve())
    async with AsyncFileLock(
        str(root / ".projects.lock"), run_in_executor=False, preserve_lock_file=True
    ):
        projects = await _read(root)
        if name not in projects or old_path not in projects[name]:
            raise ProjectRegistryError(f"project checkout is not registered: {old}")
        if old_path == new_path:
            return
        if any(
            new_path in entries and key != name for key, entries in projects.items()
        ):
            raise ProjectRegistryError(
                f"checkout already belongs to another project: {new}"
            )
        projects[name] = sorted({*projects[name], new_path} - {old_path})
        await replace_text(
            root / ".projects.json",
            json.dumps({"version": 1, "projects": projects}, indent=2) + "\n",
        )
