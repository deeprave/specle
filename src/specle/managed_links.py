"""Maintain individually owned native-discovery links to shared skills."""

import base64
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name
from specle.file_writing import replace_text


class ManagedLinkError(ValueError):
    """A managed skill link cannot be safely maintained."""


async def recorded_link_mode(project: Path) -> str | None:
    """Return the previously requested discovery mode, if any."""
    manifest = anyio.Path(project) / ".specle" / ".managed-skill-links.json"
    try:
        state = json.loads(await manifest.read_text())
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, ValueError) as error:
        raise ManagedLinkError(
            f"cannot read managed link manifest: {manifest}"
        ) from error
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or not isinstance(state.get("links"), dict)
    ):
        raise ManagedLinkError(f"invalid managed link manifest: {manifest}")
    mode = state.get("mode", "normal")
    if not isinstance(mode, str) or mode not in {"normal", "admin", "user"}:
        raise ManagedLinkError(f"invalid managed link mode: {manifest}")
    return mode


async def _link_matches(link: anyio.Path, target: str) -> bool:
    if not await link.is_symlink() and not await link.is_junction():
        return False
    return await link.resolve() == await anyio.Path(target).resolve()


async def _create_link(link: anyio.Path, target: str, *, mode: str) -> None:
    if mode == "user":
        link_arg = base64.b64encode(str(link).encode("utf-8")).decode("ascii")
        target_arg = base64.b64encode(target.encode("utf-8")).decode("ascii")
        command = (
            "$ErrorActionPreference='Stop';"
            f"$link=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{link_arg}'));"
            f"$target=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{target_arg}'));"
            "New-Item -ItemType Junction -Path $link -Target $target | Out-Null"
        )
        encoded = base64.b64encode(command.encode("utf-16le")).decode("ascii")
        result = await anyio.run_process(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-EncodedCommand",
                encoded,
            ],
            check=False,
        )
        if result.returncode:
            raise ManagedLinkError(
                f"cannot create skill junction {link}: {(result.stderr or result.stdout).decode(errors='replace').strip()}"
            )
        return
    try:
        await link.symlink_to(target, target_is_directory=True)
    except OSError as error:
        if sys.platform == "win32" and getattr(error, "winerror", None) == 1314:
            raise ManagedLinkError(
                "Windows lacks permission to create symlinks; retry with --links --admin for UAC or --links --user for junctions"
            ) from error
        raise ManagedLinkError(f"cannot create skill link {link}: {error}") from error


async def _create_elevated_links(
    pairs: list[tuple[anyio.Path, str]], control: anyio.Path
) -> tuple[list[str], list[str]]:
    """Request one UAC elevation for the exact, immutable set of link paths."""
    link_root = pairs[0][0].parent
    target_root = Path(pairs[0][1]).parent
    if any(
        link.parent != link_root
        or Path(target).parent != target_root
        or link.name != Path(target).name
        for link, target in pairs
    ):
        return [], ["invalid elevated skill-link request"]
    payload = base64.b64encode(
        json.dumps(
            {
                "links": str(link_root),
                "targets": str(target_root),
                "names": [link.name for link, _ in pairs],
            }
        ).encode()
    ).decode("ascii")
    result = control / f".elevated-links-{uuid4().hex}.json"
    python_paths = base64.b64encode(
        json.dumps(
            [str(await anyio.Path(item or ".").resolve()) for item in sys.path]
        ).encode()
    ).decode("ascii")
    bootstrap = (
        "import sys,base64,json,runpy;"
        f"sys.path[:0]=json.loads(base64.b64decode('{python_paths}'));"
        "runpy.run_module('specle.elevated_links',run_name='__main__')"
    )
    arguments = f'-c "{bootstrap}" {payload} "{result}"'

    def quote(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    command = (
        f"$p = Start-Process -FilePath {quote(sys.executable)} "
        f"-ArgumentList {quote(arguments)} -Verb RunAs -Wait -PassThru -ErrorAction Stop; "
        "exit $p.ExitCode"
    )
    encoded = base64.b64encode(command.encode("utf-16le")).decode("ascii")
    try:
        process = await anyio.run_process(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-EncodedCommand",
                encoded,
            ],
            check=False,
        )
        try:
            data = json.loads(await result.read_text())
        except (OSError, UnicodeError, ValueError):
            detail = (process.stderr or process.stdout).decode(errors="replace").strip()
            if detail.startswith("#< CLIXML"):
                detail = ""
            return [], [
                "UAC was declined or the elevated helper was unavailable"
                + (f": {detail}" if detail else "")
            ]
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("created"), list)
            or not isinstance(data.get("errors"), list)
        ):
            return [], ["invalid result from elevated skill-link helper"]
        requested = {link.name for link, _ in pairs}
        created = [
            name
            for name in data["created"]
            if isinstance(name, str) and name in requested
        ]
        errors = [str(error) for error in data["errors"]]
        missing = requested - set(created)
        if missing and not errors:
            errors.append(
                "elevated helper did not create: " + ", ".join(sorted(missing))
            )
        if process.returncode and not errors:
            errors.append(
                f"elevated skill-link helper exited with code {process.returncode}"
            )
        return created, errors
    except OSError as error:
        return [], [f"cannot request UAC elevation: {error}"]
    finally:
        with anyio.CancelScope(shield=True):
            await result.unlink(missing_ok=True)


async def refresh_skill_links(
    project: Path,
    managed: Path,
    names: list[str],
    *,
    mode: str = "normal",
    lock_local: bool = True,
) -> None:
    """Create or retire only links recorded as owned by this project."""
    if mode not in {"normal", "user", "admin"}:
        raise ManagedLinkError("invalid skill link mode")
    root = anyio.Path(project)
    skills = root / ".agents" / "skills"
    if await skills.is_symlink() or await (root / ".agents").is_symlink():
        raise ManagedLinkError("project skill directory is a symlink")
    await skills.mkdir(parents=True, exist_ok=True)
    control = root / ".specle"
    await control.mkdir(parents=True, exist_ok=True)
    manifest = control / ".managed-skill-links.json"
    lock = (
        AsyncFileLock(
            str(control / ".managed-skill-links.lock"),
            run_in_executor=False,
            preserve_lock_file=True,
        )
        if lock_local
        else None
    )
    async with lock if lock is not None else nullcontext():
        try:
            state = json.loads(await manifest.read_text())
        except FileNotFoundError:
            state = {"version": 1, "links": {}, "mode": "normal"}
        except (OSError, UnicodeError, ValueError) as error:
            raise ManagedLinkError(
                f"cannot read managed link manifest: {manifest}"
            ) from error
        if (
            not isinstance(state, dict)
            or state.get("version") != 1
            or not isinstance(state.get("links"), dict)
        ):
            raise ManagedLinkError(f"invalid managed link manifest: {manifest}")
        links = state["links"]
        assert isinstance(links, dict)
        if any(
            not isinstance(name, str)
            or not is_change_name(name)
            or not isinstance(target, str)
            or not Path(target).is_absolute()
            for name, target in links.items()
        ):
            raise ManagedLinkError(f"invalid managed link manifest: {manifest}")
        for name, previous in links.items():
            link = skills / name
            if await link.is_junction() and await _link_matches(link, previous):
                mode = "user"
                break
        state["mode"] = mode
        wanted = set(names)
        if any(not is_change_name(name) for name in wanted):
            raise ManagedLinkError("invalid managed skill name")
        issues = []
        for name, previous in list(links.items()):
            link = skills / name
            desired = str(managed / "skills" / name)
            if (
                name in wanted
                and previous == desired
                and await _link_matches(link, previous)
                and ((mode == "user") == await link.is_junction())
            ):
                continue
            if await _link_matches(link, previous):
                await link.unlink()
            elif (
                await link.exists()
                or await link.is_symlink()
                or await link.is_junction()
            ):
                issues.append(f"preserved modified skill path: {link}")
            del links[name]
            await replace_text(manifest, json.dumps(state, indent=2) + "\n")
        pending_elevated = []
        for name in sorted(wanted):
            if name in links:
                continue
            link = skills / name
            desired = str(managed / "skills" / name)
            if (
                await link.exists()
                or await link.is_symlink()
                or await link.is_junction()
            ):
                if await _link_matches(link, desired):
                    continue
                issues.append(f"preserved existing skill path: {link}")
                continue
            if mode == "admin":
                pending_elevated.append((link, desired))
                continue
            await _create_link(link, desired, mode=mode)
            links[name] = desired
            await replace_text(manifest, json.dumps(state, indent=2) + "\n")
        if pending_elevated:
            if lock is not None:
                await lock.release()
            try:
                created, elevation_errors = await _create_elevated_links(
                    pending_elevated, control
                )
            finally:
                with anyio.CancelScope(shield=True):
                    if lock is not None:
                        await lock.acquire()
            try:
                state = json.loads(await manifest.read_text())
            except FileNotFoundError:
                state = {"version": 1, "links": {}, "mode": "normal"}
            except (OSError, UnicodeError, ValueError) as error:
                raise ManagedLinkError(
                    f"cannot reread managed link manifest: {manifest}"
                ) from error
            if (
                not isinstance(state, dict)
                or state.get("version") != 1
                or not isinstance(state.get("links"), dict)
            ):
                raise ManagedLinkError(f"invalid managed link manifest: {manifest}")
            links = state["links"]
            assert isinstance(links, dict)
            state["mode"] = mode
            for link, desired in pending_elevated:
                if link.name in created:
                    if link.name in links and links[link.name] != desired:
                        issues.append(f"managed link changed during elevation: {link}")
                    elif await _link_matches(link, desired):
                        links[link.name] = desired
                    else:
                        issues.append(f"elevated link changed after creation: {link}")
            await replace_text(manifest, json.dumps(state, indent=2) + "\n")
            issues.extend(elevation_errors)
        if issues:
            raise ManagedLinkError("\n".join(issues))
        state["mode"] = mode
        await replace_text(manifest, json.dumps(state, indent=2) + "\n")
