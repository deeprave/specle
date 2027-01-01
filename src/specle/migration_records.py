"""Prepare verified, recoverable copies of change records."""

import base64
import errno
import hashlib
import json
import logging
import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import anyio
from filelock import AsyncFileLock

from specle.collection_locks import collection_lock
from specle.file_writing import replace_text

_LOG = logging.getLogger(__name__)


class MigrationRecordError(ValueError):
    """A record cannot be copied without losing or replacing content."""


async def _set_mtime_ns(path: anyio.Path, mtime_ns: int) -> None:
    if sys.platform == "win32":
        ticks = mtime_ns // 100
        await _windows_security_command(
            "$ErrorActionPreference='Stop'; "
            "$epoch=[DateTime]::new(1970,1,1,0,0,0,[DateTimeKind]::Utc); "
            f"$item=Get-Item -LiteralPath {_powershell_literal(path)} -Force; "
            f"$item.LastWriteTimeUtc=$epoch.AddTicks([long]{ticks})"
        )
    else:
        seconds, nanos = divmod(mtime_ns, 1_000_000_000)
        instant = datetime.fromtimestamp(seconds, tz=UTC)
        stamp = (
            f"{instant.year:04d}-{instant.month:02d}-{instant.day:02d}T"
            f"{instant.hour:02d}:{instant.minute:02d}:{instant.second:02d}"
            f".{nanos:09d}Z"
        )
        result = await anyio.run_process(
            ["touch", "-hcm", "-d", stamp, "--", str(path)], check=False
        )
        if result.returncode:
            raise OSError(result.stderr.decode(errors="replace").strip())


async def _restore_mtime(path: anyio.Path, mtime_ns: object) -> None:
    if isinstance(mtime_ns, bool) or not isinstance(mtime_ns, int):
        _LOG.info("Cannot restore modification time for %s: invalid saved time", path)
        return
    try:
        if await path.is_symlink() or await path.is_junction():
            _LOG.info("Cannot restore modification time for linked path %s", path)
            return
        if (await path.stat()).st_mtime_ns == mtime_ns:
            return
        await _set_mtime_ns(path, mtime_ns)
        actual = (await path.stat()).st_mtime_ns
        if actual != mtime_ns:
            _LOG.info("Modification time for %s was rounded by the filesystem", path)
    except (OSError, ValueError, OverflowError) as error:
        _LOG.info("Cannot restore modification time for %s: %s", path, error)


async def _replace_status_preserving_posix_acl(
    status_path: anyio.Path, contents: str, *, mode: int
) -> None:
    temporary = status_path.with_name(f".{status_path.name}.{uuid4().hex}.tmp")
    try:
        original_acl = (await _permission_acls(status_path, {})).get("")
        result = await anyio.run_process(
            [
                "/bin/cp",
                "-a" if sys.platform.startswith("linux") else "-p",
                str(status_path),
                str(temporary),
            ],
            check=False,
        )
        if result.returncode:
            raise MigrationRecordError(
                f"cannot preserve permissions for {status_path}: "
                + result.stderr.decode(errors="replace").strip()
            )
        await temporary.chmod(mode | 0o200)
        await temporary.write_text(contents)
        await temporary.chmod(mode)
        if (await _permission_acls(temporary, {})).get("") != original_acl:
            raise MigrationRecordError(f"cannot preserve permissions for {status_path}")
        await temporary.replace(status_path)
    finally:
        with anyio.CancelScope(shield=True):
            await temporary.unlink(missing_ok=True)


async def _replace_status(status_path: anyio.Path, contents: str, *, mode: int) -> None:
    if sys.platform == "darwin" or sys.platform.startswith("linux"):
        await _replace_status_preserving_posix_acl(status_path, contents, mode=mode)
    elif sys.platform == "win32":
        temporary = status_path.with_name(f".{status_path.name}.{uuid4().hex}.tmp")
        try:
            original_acl = (await _permission_acls(status_path, {})).get("")
            async with await temporary.open(
                "x", encoding="utf-8", newline=""
            ) as handle:
                await handle.write(contents)
            await _copy_windows_acl(status_path, temporary)
            await temporary.chmod(mode)
            if (await _permission_acls(temporary, {})).get("") != original_acl:
                raise MigrationRecordError(
                    f"cannot preserve permissions for {status_path}"
                )
            await temporary.replace(status_path)
        finally:
            with anyio.CancelScope(shield=True):
                await temporary.unlink(missing_ok=True)
    else:
        await replace_text(status_path, contents, mode=mode)


async def _windows_security_command(script: str) -> str:
    script = (
        "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); " + script
    )
    command = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    result = await anyio.run_process(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", command],
        check=False,
    )
    if result.returncode:
        raise MigrationRecordError(
            "cannot preserve Windows permissions: "
            + result.stderr.decode(errors="replace").strip()
        )
    return result.stdout.decode(errors="replace").strip()


def _powershell_literal(value: anyio.Path) -> str:
    return "'" + str(value).replace("'", "''") + "'"


async def _copy_windows_acl(source: anyio.Path, target: anyio.Path) -> None:
    await _windows_security_command(
        "$ErrorActionPreference='Stop'; "
        f"$acl=Get-Acl -LiteralPath {_powershell_literal(source)}; "
        f"Set-Acl -LiteralPath {_powershell_literal(target)} -AclObject $acl"
    )


def _normalise_windows_acl(value: str) -> str:
    prefix, found, dacl = value.partition("D:")
    if not found:
        return value
    flags, found_ace, aces = dacl.partition("(")
    # Windows may set the auto-inherited bookkeeping flag when an identical
    # descriptor is applied to a new file. It does not change the ACEs.
    return prefix + found + flags.replace("AI", "") + found_ace + aces


def _windows_acl_batches(directory: anyio.Path, names: list[str]) -> list[str]:
    prefix = "$ErrorActionPreference='Stop'; $out=@{}; "
    suffix = "[Console]::Out.Write(($out | ConvertTo-Json -Compress))"
    statements: list[str] = []
    batches: list[str] = []
    for name in names:
        item = directory / name if name else directory
        key = "'" + name.replace("'", "''") + "'"
        statement = (
            f"$out[{key}]=(Get-Acl -LiteralPath {_powershell_literal(item)}).Sddl; "
        )
        candidate = prefix + "".join([*statements, statement]) + suffix
        # EncodedCommand is UTF-16 encoded and then base64 encoded.
        if len(candidate.encode("utf-16-le")) * 4 // 3 > 26000:
            if not statements:
                raise MigrationRecordError(
                    f"path is too long to inspect permissions: {item}"
                )
            batches.append(prefix + "".join(statements) + suffix)
            statements = []
            candidate = prefix + statement + suffix
            if len(candidate.encode("utf-16-le")) * 4 // 3 > 26000:
                raise MigrationRecordError(
                    f"path is too long to inspect permissions: {item}"
                )
        statements.append(statement)
    if statements:
        batches.append(prefix + "".join(statements) + suffix)
    return batches


@asynccontextmanager
async def _shared_auxiliary_lock(shared: anyio.Path, key: str) -> AsyncGenerator[None]:
    if key.startswith("sessions/"):
        lock_file = shared / "sessions" / ".lock"
        await lock_file.parent.mkdir(parents=True, exist_ok=True)
        lock = AsyncFileLock(
            str(lock_file), run_in_executor=False, preserve_lock_file=True
        )
    else:
        lock_file = shared / (
            "context.lock" if key == "context.json" else "capability/.lock"
        )
        await lock_file.parent.mkdir(parents=True, exist_ok=True)
        lock = collection_lock(Path(lock_file), exclusive=True)
    with anyio.fail_after(30):
        await lock.__aenter__()
    try:
        yield
    finally:
        with anyio.CancelScope(shield=True):
            await lock.__aexit__(None, None, None)


async def _snapshot(directory: anyio.Path) -> dict[str, tuple[str, bytes | str]]:
    files: dict[str, tuple[str, bytes | str]] = {}

    async def visit(parent: anyio.Path, prefix: str) -> None:
        async for item in parent.iterdir():
            name = f"{prefix}/{item.name}" if prefix else item.name
            if await item.is_junction():
                raise MigrationRecordError(
                    f"junction requires user-directed migration: {item}"
                )
            if await item.is_symlink():
                kind = "dirlink" if await item.is_dir() else "link"
                files[name] = (kind, str(await item.readlink()))
            elif await item.is_dir():
                files[name] = ("directory", "")
                await visit(item, name)
            elif await item.is_file():
                files[name] = ("file", await item.read_bytes())
            else:
                raise MigrationRecordError(f"unsupported record entry: {item}")

    if (
        await directory.is_symlink()
        or await directory.is_junction()
        or not await directory.is_dir()
    ):
        raise MigrationRecordError(f"record is not a directory: {directory}")
    await visit(directory, "")
    return files


async def _capture_record_mtimes(
    source: anyio.Path,
    target: anyio.Path,
    *,
    project: str,
    prefer_source: bool = False,
) -> dict[str, object]:
    times: dict[str, object] = {"directories": {}}
    directories = times["directories"]
    assert isinstance(directories, dict)
    try:
        source_entries = await _snapshot(source)
        target_exists = (
            not prefer_source
            and await target.is_dir()
            and not await target.is_symlink()
        )
        target_entries = await _snapshot(target) if target_exists else {}
        names = {""}
        for entries in (source_entries, target_entries):
            names.update(
                name for name, (kind, _) in entries.items() if kind == "directory"
            )
        for name in names:
            original = (
                target
                if target_exists
                and (not name or target_entries.get(name, (None,))[0] == "directory")
                else source
            )
            item = original / name if name else original
            try:
                directories[name] = (await item.stat()).st_mtime_ns
            except OSError as error:
                _LOG.info("Cannot read modification time for %s: %s", item, error)
        source_status = source / "status.json"
        target_status = target / "status.json"
        if target_entries.get("status.json", (None,))[0] == "file":
            candidate = target_status
        elif source_entries.get("status.json", (None,))[0] == "file":
            candidate = source_status
        else:
            return times
        try:
            status = json.loads(await candidate.read_text())
            if isinstance(status, dict) and status.get("project") == project:
                times["status"] = (await candidate.stat()).st_mtime_ns
        except (OSError, UnicodeError, ValueError) as error:
            _LOG.info("Cannot read modification time for %s: %s", candidate, error)
    except (OSError, UnicodeError, ValueError) as error:
        _LOG.info(
            "Cannot capture directory modification times for %s: %s", source, error
        )
    return times


async def _restore_record_mtimes(target: anyio.Path, saved: object) -> None:
    if not isinstance(saved, dict) or not isinstance(saved.get("directories"), dict):
        _LOG.info(
            "Cannot restore directory modification times for %s: invalid saved times",
            target,
        )
        return
    try:
        entries = await _snapshot(target)
    except (OSError, UnicodeError, ValueError) as error:
        _LOG.info(
            "Cannot inspect directory modification times for %s: %s", target, error
        )
        return
    if "status" in saved and entries.get("status.json", (None,))[0] == "file":
        await _restore_mtime(target / "status.json", saved["status"])
    valid = {""} | {name for name, (kind, _) in entries.items() if kind == "directory"}
    directories = saved["directories"]
    assert isinstance(directories, dict)
    for name in sorted(
        directories, key=lambda value: (str(value).count("/"), str(value)), reverse=True
    ):
        if not isinstance(name, str) or name not in valid:
            _LOG.info(
                "Cannot restore directory modification time for %s: invalid path",
                target,
            )
            continue
        await _restore_mtime(target / name if name else target, directories[name])


async def _remove_tree(directory: anyio.Path) -> None:
    if (
        await directory.is_symlink()
        or await directory.is_junction()
        or not await directory.is_dir()
    ):
        await directory.unlink(missing_ok=True)
        return
    mode = (await directory.stat()).st_mode & 0o7777
    if not mode & 0o200:
        await directory.chmod(mode | 0o700)
    async for item in directory.iterdir():
        await _remove_tree(item)
    await directory.rmdir()


async def _modes(
    directory: anyio.Path, snapshot: dict[str, tuple[str, bytes | str]]
) -> dict[str, int]:
    return {
        name: (await (directory / name).stat()).st_mode & 0o7777
        for name, (kind, _) in snapshot.items()
        if kind not in {"link", "dirlink"}
    }


async def _permission_acls(
    directory: anyio.Path, snapshot: dict[str, tuple[str, bytes | str]]
) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    names = [""] + [
        name for name, (kind, _) in snapshot.items() if kind not in {"link", "dirlink"}
    ]
    if sys.platform == "win32":
        for script in _windows_acl_batches(directory, names):
            data = json.loads(await _windows_security_command(script))
            if not isinstance(data, dict):
                raise MigrationRecordError(
                    f"cannot inspect permissions for {directory}"
                )
            for name, value in data.items():
                if not isinstance(name, str) or not isinstance(value, str):
                    raise MigrationRecordError(
                        f"cannot inspect permissions for {directory}"
                    )
                result[name] = [_normalise_windows_acl(value)]
        return result
    if sys.platform.startswith("linux"):
        names = [""] + list(snapshot)
        acl_environment = os.environ.copy()
        acl_environment.pop("POSIXLY_CORRECT", None)
        for name in names:
            item = directory / name if name else directory
            info = await item.lstat()
            entries = [f"owner:{info.st_uid}:{info.st_gid}"]
            label = await anyio.run_process(["ls", "-Zd", "--", str(item)], check=False)
            if label.returncode or not label.stdout.split():
                if (
                    await anyio.Path("/sys/fs/selinux/enforce").exists()
                    or await anyio.Path("/sys/fs/smackfs").exists()
                ):
                    raise MigrationRecordError(
                        f"cannot inspect security context for {item}"
                    )
            else:
                context = label.stdout.split(maxsplit=1)[0].decode()
                if context != "?":
                    entries.append(f"security-context:{context}")
            if name and snapshot[name][0] in {"link", "dirlink"}:
                result[name] = entries
                continue
            try:
                command = await anyio.run_process(
                    ["getfacl", "-cpn", "--", str(item)],
                    check=False,
                    env=acl_environment,
                )
            except FileNotFoundError:
                version = await anyio.run_process(["ls", "--version"], check=False)
                if version.returncode or b"GNU coreutils" not in version.stdout:
                    raise MigrationRecordError(
                        f"cannot inspect access-control permissions for {item}; getfacl is required"
                    ) from None
                listing = await anyio.run_process(
                    ["ls", "-ld", "--", str(item)], check=False
                )
                if listing.returncode or not listing.stdout.split():
                    raise MigrationRecordError(
                        f"cannot inspect permissions for {item}"
                    ) from None
                if b"+" in listing.stdout.split(maxsplit=1)[0]:
                    raise MigrationRecordError(
                        f"cannot inspect access-control permissions for {item}; getfacl is required"
                    ) from None
                result[name] = entries
                continue
            if command.returncode:
                raise MigrationRecordError(
                    f"cannot inspect permissions for {item}: "
                    + command.stderr.decode(errors="replace").strip()
                )
            lines = [line for line in command.stdout.decode().splitlines() if line]
            if any(
                not line.startswith(("user::", "group::", "other::")) for line in lines
            ):
                entries.extend(lines)
            result[name] = entries
        return result
    if sys.platform != "darwin":
        return {}
    # macOS can attach ACLs and flags to the link itself; inspect those
    # without following its target as well as the regular entries.
    names = [""] + list(snapshot)
    for name in names:
        item = directory / name if name else directory
        command = await anyio.run_process(["/bin/ls", "-lden", str(item)], check=False)
        if command.returncode:
            raise MigrationRecordError(
                f"cannot inspect permissions for {item}: "
                + command.stderr.decode(errors="replace").strip()
            )
        entries = [line.strip() for line in command.stdout.decode().splitlines()[1:]]
        info = await item.lstat()
        entries.insert(0, f"owner:{info.st_uid}:{info.st_gid}")
        flags = getattr(info, "st_flags", 0)
        if flags:
            entries.append(f"file-flags:{flags}")
        if entries:
            result[name] = entries
    return result


def _snapshot_fingerprint(
    snapshot: dict[str, tuple[str, bytes | str]],
    modes: dict[str, int],
    root_mode: int,
    acls: dict[str, list[str]] | None = None,
) -> str:
    evidence = [
        [
            name,
            kind,
            hashlib.sha256(content).hexdigest()
            if isinstance(content, bytes)
            else content,
            modes.get(name),
        ]
        for name, (kind, content) in sorted(snapshot.items())
    ]
    payload: list[object] = [root_mode, evidence]
    if acls:
        payload.append(acls)
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=True, sort_keys=True).encode()
    ).hexdigest()


async def _fingerprint(directory: anyio.Path) -> str:
    snapshot = await _snapshot(directory)
    return _snapshot_fingerprint(
        snapshot,
        await _modes(directory, snapshot),
        (await directory.stat()).st_mode & 0o7777,
        await _permission_acls(directory, snapshot),
    )


async def preflight_source(source: anyio.Path, *, project: str) -> None:
    """Check a local record can be inspected and has valid project ownership."""
    if await source.is_symlink() or await source.is_junction():
        raise MigrationRecordError(f"linked change record cannot be migrated: {source}")
    snapshot = await _snapshot(source)
    await _modes(source, snapshot)
    await _permission_acls(source, snapshot)
    entry = snapshot.get("status.json")
    if not entry or entry[0] != "file":
        raise MigrationRecordError(f"missing record status: {source}")
    try:
        status = json.loads(entry[1])
    except (TypeError, ValueError) as error:
        raise MigrationRecordError(f"invalid record status: {source}") from error
    if not isinstance(status, dict):
        raise MigrationRecordError(f"invalid record status: {source}")
    if "project" in status and status["project"] != project:
        raise MigrationRecordError(f"record belongs to another project: {source}")


async def preflight_duplicate(
    source: anyio.Path, target: anyio.Path, *, project: str
) -> list[str]:
    """Report existing duplicate-content and permission conflicts without writes."""
    original = await _snapshot(source)
    existing = await _snapshot(target)
    modes = await _modes(source, original)
    existing_modes = await _modes(target, existing)
    acls = await _permission_acls(source, original)
    existing_acls = await _permission_acls(target, existing)
    issues = []
    if (await source.stat()).st_mode & 0o7777 != (
        await target.stat()
    ).st_mode & 0o7777 or acls.get("") != existing_acls.get(""):
        issues.append(f"destination permissions differ: {target}")
    for name, entry in original.items():
        if name not in existing:
            continue
        if modes.get(name) != existing_modes.get(name) or acls.get(
            name
        ) != existing_acls.get(name):
            issues.append(f"destination permissions differ: {target / name}")
        if name == "status.json" and entry[0] == existing[name][0] == "file":
            try:
                wanted = json.loads(entry[1])
                present = json.loads(existing[name][1])
                if not isinstance(wanted, dict) or not isinstance(present, dict):
                    raise TypeError("status must be an object")
                if wanted.get("project") not in (None, project):
                    issues.append(f"record belongs to another project: {source}")
                wanted.setdefault("project", project)
                present.setdefault("project", project)
                if wanted != present:
                    issues.append(f"destination status differs: {target / name}")
            except (ValueError, TypeError) as error:
                issues.append(f"invalid duplicate status {target / name}: {error}")
        elif existing[name] != entry:
            issues.append(f"destination content differs: {target / name}")
    return issues


def _content_fingerprint(
    content: bytes, mode: int, acl: list[str] | None = None
) -> str:
    evidence = hashlib.sha256(content).digest() + mode.to_bytes(4, "big")
    if acl:
        evidence += json.dumps(acl, ensure_ascii=True).encode()
    return hashlib.sha256(evidence).hexdigest()


async def _file_fingerprint(file: anyio.Path) -> str:
    if await file.is_symlink() or not await file.is_file():
        raise MigrationRecordError(f"not a regular file: {file}")
    content = await file.read_bytes()
    mode = (await file.stat()).st_mode & 0o7777
    acl = (await _permission_acls(file, {})).get("")
    return _content_fingerprint(content, mode, acl)


async def _prepare_auxiliary_file(
    source: anyio.Path,
    target: anyio.Path,
    *,
    project: str,
    session: bool,
    preflight: bool = False,
) -> str:
    if await source.is_symlink() or not await source.is_file():
        raise MigrationRecordError(f"not a regular file: {source}")
    original = await source.read_bytes()
    mode = (await source.stat()).st_mode & 0o7777
    acl = (await _permission_acls(source, {})).get("")
    content = original
    if session:
        try:
            value = json.loads(content)
        except (ValueError, TypeError) as error:
            raise MigrationRecordError(f"invalid session: {source}") from error
        if not isinstance(value, dict) or value.get("spec") != source.stem:
            raise MigrationRecordError(f"invalid session: {source}")
        if value.get("project") not in (None, project):
            raise MigrationRecordError(f"session belongs to another project: {source}")
        value["project"] = project
        content = (json.dumps(value, indent=2) + "\n").encode()
    if await target.exists() or await target.is_symlink():
        if await target.is_symlink() or not await target.is_file():
            raise MigrationRecordError(f"destination is not a regular file: {target}")
        existing = await target.read_bytes()
        if session:
            try:
                same = json.loads(content) == json.loads(existing)
            except (ValueError, TypeError):
                same = False
        else:
            same = content == existing
        if not same:
            raise MigrationRecordError(f"destination content differs: {target}")
        if (await target.stat()).st_mode & 0o7777 != mode or (
            await _permission_acls(target, {})
        ).get("") != acl:
            raise MigrationRecordError(f"destination permissions differ: {target}")
        return _content_fingerprint(original, mode, acl)
    if preflight:
        return _content_fingerprint(original, mode, acl)
    await target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.parent / f".{target.name}.migration-{uuid4().hex}"
    try:
        if sys.platform == "darwin" or sys.platform.startswith("linux"):
            copied = await anyio.run_process(
                [
                    "/bin/cp",
                    "-a" if sys.platform.startswith("linux") else "-p",
                    str(source),
                    str(temporary),
                ],
                check=False,
            )
            if copied.returncode:
                raise MigrationRecordError(
                    f"cannot preserve permissions for {source}: "
                    + copied.stderr.decode(errors="replace").strip()
                )
            await temporary.chmod(mode | 0o200)
            await temporary.write_bytes(content)
        else:
            async with await temporary.open("xb") as handle:
                await handle.write(content)
            if sys.platform == "win32":
                await _copy_windows_acl(source, temporary)
        await temporary.chmod(mode)
        if (await _permission_acls(temporary, {})).get("") != acl:
            raise MigrationRecordError(f"cannot preserve permissions for {source}")
        if (
            await source.read_bytes() != original
            or (await source.stat()).st_mode & 0o7777 != mode
            or (await _permission_acls(source, {})).get("") != acl
        ):
            raise MigrationRecordError(f"source changed during migration: {source}")
        await temporary.rename(target)
        return _content_fingerprint(original, mode, acl)
    finally:
        with anyio.CancelScope(shield=True):
            await temporary.unlink(missing_ok=True)


async def prepare_records(
    local: anyio.Path, shared: anyio.Path, *, project: str
) -> list[str]:
    """Prepare independent records and retain evidence for safe retries.

    The caller must run collision preflight and ensure local work is idle.
    Same-filesystem records may be moved before the control binding changes.
    """
    if not isinstance(project, str) or not project.strip():
        raise MigrationRecordError("invalid project identity")
    journal = local / ".shared-migration.json"
    destination = str(await shared.resolve())
    try:
        state = json.loads(await journal.read_text())
    except FileNotFoundError:
        state = {"version": 1, "destination": destination, "records": {}}
        await replace_text(journal, json.dumps(state, indent=2) + "\n")
    except (OSError, UnicodeError, ValueError) as error:
        raise MigrationRecordError(
            f"cannot read migration journal: {journal}"
        ) from error
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or state.get("destination") != destination
        or not isinstance(state.get("records"), dict)
    ):
        raise MigrationRecordError(
            f"invalid or conflicting migration journal: {journal}"
        )
    records = state["records"]
    assert isinstance(records, dict)
    times = state.get("mtimes")
    if times is None:
        times = {}
        state["mtimes"] = times
    elif not isinstance(times, dict):
        _LOG.info("Cannot use saved modification times in %s", journal)
        times = {}
    errors = []
    for folder in (
        shared,
        *(shared / name for name in ("changes", "archive", "sessions", "capability")),
    ):
        if await folder.is_dir():
            async for entry in folder.iterdir():
                if entry.name.startswith(".") and ".migration-" in entry.name:
                    errors.append(
                        f"unverified migration staging requires inspection: {entry}"
                    )
    visited: set[str] = set()
    successful: set[str] = set()
    for collection in ("changes", "archive"):
        folder = local / collection
        if not await folder.is_dir():
            continue
        async for source in folder.iterdir():
            if source.name in {".lock", ".gitignore"} or source.name.endswith(".lock"):
                continue
            key = f"{collection}/{source.name}"
            if source.name.startswith("."):
                errors.append(f"{key}: unexpected local collection entry")
                continue
            if not await source.is_dir():
                errors.append(f"{key}: not a change directory")
                continue
            visited.add(key)
            target = shared / collection / source.name
            try:
                old = records.get(key)
                if key not in times:
                    moving_copy = isinstance(old, dict) and bool(old.get("moving"))
                    if old is None or moving_copy:
                        times[key] = await _capture_record_mtimes(
                            source, target, project=project, prefer_source=moving_copy
                        )
                        try:
                            await replace_text(
                                journal, json.dumps(state, indent=2) + "\n"
                            )
                        except OSError as error:
                            _LOG.info(
                                "Cannot save modification times for %s: %s",
                                source,
                                error,
                            )
                            times.pop(key, None)
                    else:
                        _LOG.info(
                            "Original modification times are unavailable for %s", source
                        )
                if old is not None:
                    if isinstance(old, dict) and old.get("moved"):
                        raise MigrationRecordError(
                            f"source reappeared after migration: {source}"
                        )
                    if not isinstance(old, dict) or await _fingerprint(
                        source
                    ) != old.get("source"):
                        raise MigrationRecordError(
                            f"source changed since migration: {source}"
                        )
                    if old.get("moving") and (
                        await target.exists() or await target.is_symlink()
                    ):
                        if await _fingerprint(target) != old.get("destination"):
                            raise MigrationRecordError(
                                f"destination changed during migration: {target}"
                            )
                        records[key] = {
                            "source": old["source"],
                            "destination": old["destination"],
                            "moved": False,
                        }
                        await replace_text(journal, json.dumps(state, indent=2) + "\n")
                        successful.add(key)
                        continue
                    if not old.get("moving") and await _fingerprint(target) != old.get(
                        "destination"
                    ):
                        raise MigrationRecordError(
                            f"destination changed since migration: {target}"
                        )
                elif not await target.exists() and not await target.is_symlink():
                    original = await _snapshot(source)
                    modes = await _modes(source, original)
                    acls = await _permission_acls(source, original)
                    root_mode = (await source.stat()).st_mode & 0o7777
                    status_entry = original.get("status.json")
                    if not status_entry or status_entry[0] != "file":
                        raise MigrationRecordError(f"missing record status: {source}")
                    status = json.loads(status_entry[1])
                    if not isinstance(status, dict) or (
                        "project" in status and status["project"] != project
                    ):
                        raise MigrationRecordError(f"invalid record project: {source}")
                    prepared = dict(original)
                    if "project" not in status:
                        status["project"] = project
                        prepared["status.json"] = (
                            "file",
                            (json.dumps(status, indent=2) + "\n").encode(),
                        )
                    records[key] = {
                        "source": _snapshot_fingerprint(
                            original, modes, root_mode, acls
                        ),
                        "destination": _snapshot_fingerprint(
                            prepared, modes, root_mode, acls
                        ),
                        "moving": True,
                    }
                    await replace_text(journal, json.dumps(state, indent=2) + "\n")
                source_fingerprint = await prepare_record(
                    source,
                    target,
                    project=project,
                    move=bool(records.get(key, {}).get("moving")),
                )
                destination_fingerprint = await _fingerprint(target)
                evidence = records.get(key)
                if (
                    isinstance(evidence, dict)
                    and evidence.get("moving")
                    and (
                        source_fingerprint != evidence.get("source")
                        or destination_fingerprint != evidence.get("destination")
                    )
                ):
                    raise MigrationRecordError(
                        f"record changed during migration: {source}"
                    )
                records[key] = {
                    "source": source_fingerprint,
                    "destination": destination_fingerprint,
                    "moved": not await source.exists(),
                }
                await replace_text(journal, json.dumps(state, indent=2) + "\n")
                successful.add(key)
            except (OSError, UnicodeError, ValueError) as error:
                errors.append(f"{key}: {error}")
    for key in records:
        if key not in visited:
            evidence = records[key]
            try:
                if not _safe_journal_key("records", key) or not isinstance(
                    evidence, dict
                ):
                    raise MigrationRecordError("invalid migration journal entry")
                target = shared / key
                if not evidence.get("moved") and not evidence.get("moving"):
                    raise MigrationRecordError("local source moved or disappeared")
                fingerprint = await _fingerprint(target)
                if evidence.get("moving") and fingerprint == evidence.get("source"):
                    status_path = target / "status.json"
                    status = json.loads(await status_path.read_text())
                    if not isinstance(status, dict) or (
                        "project" in status and status["project"] != project
                    ):
                        raise MigrationRecordError("moved record has invalid project")
                    if "project" not in status:
                        status["project"] = project
                        await _replace_status(
                            status_path,
                            json.dumps(status, indent=2) + "\n",
                            mode=(await status_path.stat()).st_mode & 0o7777,
                        )
                    fingerprint = await _fingerprint(target)
                if fingerprint != evidence.get("destination"):
                    raise MigrationRecordError("destination changed since migration")
                evidence.pop("moving", None)
                evidence["moved"] = True
                await replace_text(journal, json.dumps(state, indent=2) + "\n")
                successful.add(key)
            except (OSError, UnicodeError, ValueError) as error:
                errors.append(f"{key}: {error}; inspect the recorded shared copy")
    auxiliary = state.setdefault("files", {})
    if not isinstance(auxiliary, dict):
        raise MigrationRecordError(f"invalid migration journal: {journal}")
    files: list[tuple[str, anyio.Path, bool]] = []
    context = local / "context.json"
    if await context.exists() or await context.is_symlink():
        files.append(("context.json", context, False))
    for collection in ("sessions", "capability"):
        folder = local / collection
        if not await folder.is_dir():
            continue
        async for entry in folder.iterdir():
            if entry.name in {".lock", ".gitignore"} or entry.name.endswith(".lock"):
                continue
            if entry.name.startswith("."):
                errors.append(
                    f"{collection}/{entry.name}: unexpected local collection entry"
                )
                continue
            files.append(
                (f"{collection}/{entry.name}", entry, collection == "sessions")
            )
    file_keys: set[str] = set()
    for key, source, session in files:
        file_keys.add(key)
        target = shared / key
        try:
            async with _shared_auxiliary_lock(shared, key):
                old = auxiliary.get(key)
                if old is not None:
                    if not isinstance(old, dict) or await _file_fingerprint(
                        source
                    ) != old.get("source"):
                        raise MigrationRecordError(
                            f"source changed since migration: {source}"
                        )
                    if await _file_fingerprint(target) != old.get("destination"):
                        raise MigrationRecordError(
                            f"destination changed since migration: {target}"
                        )
                source_fingerprint = await _prepare_auxiliary_file(
                    source, target, project=project, session=session
                )
                auxiliary[key] = {
                    "source": source_fingerprint,
                    "destination": await _file_fingerprint(target),
                }
                await replace_text(journal, json.dumps(state, indent=2) + "\n")
        except (OSError, UnicodeError, ValueError) as error:
            errors.append(f"{key}: {error}")
    for key in auxiliary:
        if key not in file_keys:
            errors.append(
                f"{key}: local source moved or disappeared; inspect the recorded shared copy"
            )
    for key in successful:
        if key not in times:
            _LOG.info(
                "Original modification times are unavailable for %s", shared / key
            )
            continue
        target = shared / key
        try:
            if await _fingerprint(target) == records[key].get("destination"):
                await _restore_record_mtimes(target, times[key])
            else:
                _LOG.info(
                    "Cannot restore modification times for %s: destination changed",
                    target,
                )
        except (OSError, UnicodeError, ValueError) as error:
            _LOG.info("Cannot restore modification times for %s: %s", target, error)
    state["ready"] = not errors
    await replace_text(journal, json.dumps(state, indent=2) + "\n")
    return errors


async def migration_ready(local: anyio.Path, shared: anyio.Path) -> bool:
    """Identify a verified journal that can resume post-connection cleanup."""
    try:
        state = json.loads(await (local / ".shared-migration.json").read_text())
    except FileNotFoundError:
        return False
    except (OSError, UnicodeError, ValueError) as error:
        raise MigrationRecordError("cannot inspect migration journal") from error
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or state.get("destination") != str(await shared.resolve())
        or not isinstance(state.get("records"), dict)
        or not isinstance(state.get("files", {}), dict)
    ):
        raise MigrationRecordError("invalid or conflicting migration journal")
    return state.get("ready") is True


def _safe_journal_key(section: str, key: object) -> bool:
    parts = key.split("/") if isinstance(key, str) else []
    return (
        len(parts) == 2
        and all(part not in {"", ".", ".."} and "\\" not in part for part in parts)
        and parts[0]
        in (
            {"changes", "archive"}
            if section == "records"
            else {"sessions", "capability"}
        )
    ) or (section == "files" and key == "context.json")


async def verify_prepared(local: anyio.Path, shared: anyio.Path) -> list[str]:
    """Revalidate every prepared item immediately before publishing the binding."""
    if not await migration_ready(local, shared):
        return ["migration journal is not ready for connection"]
    state = json.loads(await (local / ".shared-migration.json").read_text())
    errors = []
    observed: dict[str, set[str]] = {"records": set(), "files": set()}
    for collection in ("changes", "archive", "sessions", "capability"):
        folder = local / collection
        if not await folder.is_dir():
            continue
        section = "records" if collection in {"changes", "archive"} else "files"
        async for entry in folder.iterdir():
            if entry.name not in {".lock", ".gitignore"} and not entry.name.endswith(
                ".lock"
            ):
                observed[section].add(f"{collection}/{entry.name}")
    if (
        await (local / "context.json").exists()
        or await (local / "context.json").is_symlink()
    ):
        observed["files"].add("context.json")
    for section in ("records", "files"):
        for key in observed[section] - set(state.get(section, {})):
            errors.append(f"{key}: source appeared after migration preparation")
    for section in ("records", "files"):
        for key, evidence in state.get(section, {}).items():
            if not _safe_journal_key(section, key) or not isinstance(evidence, dict):
                errors.append(f"invalid migration journal entry: {key}")
                continue
            source, target = local / key, shared / key
            try:
                if (
                    section == "records"
                    and evidence.get("moved")
                    and (await source.exists() or await source.is_symlink())
                ):
                    raise MigrationRecordError(
                        f"source reappeared after migration: {source}"
                    )
                source_fingerprint = (
                    None
                    if section == "records"
                    and evidence.get("moved")
                    and not await source.exists()
                    else await (
                        _fingerprint(source)
                        if section == "records"
                        else _file_fingerprint(source)
                    )
                )
                if (
                    source_fingerprint is not None
                    and source_fingerprint != evidence.get("source")
                ):
                    raise MigrationRecordError(
                        f"source changed since migration: {source}"
                    )
                destination_fingerprint = await (
                    _fingerprint(target)
                    if section == "records"
                    else _file_fingerprint(target)
                )
                if destination_fingerprint != evidence.get("destination"):
                    raise MigrationRecordError(
                        f"destination changed since migration: {target}"
                    )
            except (OSError, UnicodeError, ValueError) as error:
                errors.append(f"{key}: {error}")
    return errors


async def cleanup_records(local: anyio.Path, shared: anyio.Path) -> list[str]:
    """Remove verified local copies after connection, retaining retry evidence."""
    journal = local / ".shared-migration.json"
    try:
        raw_binding = (await (local / "specle.dir").read_text()).strip()
        binding = anyio.Path(raw_binding)
        if not binding.is_absolute():
            binding = local.parent / binding
        if not raw_binding or await binding.resolve() != await shared.resolve():
            return ["project is not bound to the migration destination"]
        state = json.loads(await journal.read_text())
    except (OSError, UnicodeError, ValueError) as error:
        return [f"cannot inspect migration connection or journal: {error}"]
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or state.get("destination") != str(await shared.resolve())
        or not isinstance(state.get("records"), dict)
        or not isinstance(state.get("files", {}), dict)
    ):
        return [f"invalid or conflicting migration journal: {journal}"]
    errors = []
    for section in ("records", "files"):
        entries = state.get(section, {})
        for key, evidence in list(entries.items()):
            if not _safe_journal_key(section, key) or not isinstance(evidence, dict):
                errors.append(f"invalid migration journal entry: {key}")
                continue
            source, target = local / key, shared / key
            try:
                destination_fingerprint = await (
                    _fingerprint(target)
                    if section == "records"
                    else _file_fingerprint(target)
                )
                if destination_fingerprint != evidence.get("destination"):
                    raise MigrationRecordError(
                        f"destination changed since migration: {target}"
                    )
                if await source.exists() or await source.is_symlink():
                    if section == "records" and evidence.get("moved"):
                        raise MigrationRecordError(
                            f"source reappeared after migration: {source}"
                        )
                    source_fingerprint = await (
                        _fingerprint(source)
                        if section == "records"
                        else _file_fingerprint(source)
                    )
                    if source_fingerprint != evidence.get("source"):
                        raise MigrationRecordError(
                            f"source changed since migration: {source}"
                        )
                    if section == "records":
                        await _remove_tree(source)
                    else:
                        await source.unlink()
                del entries[key]
                await replace_text(journal, json.dumps(state, indent=2) + "\n")
            except (OSError, UnicodeError, ValueError) as error:
                errors.append(f"{key}: {error}")
    if not errors:
        await journal.unlink(missing_ok=True)
    return errors


async def prepare_record(
    source: anyio.Path, target: anyio.Path, *, project: str, move: bool = False
) -> str:
    """Move when requested and possible, or copy without overwriting content.

    The caller records move progress and revalidates before cutover.
    """
    if not isinstance(project, str) or not project.strip():
        raise MigrationRecordError("invalid project identity")
    original = await _snapshot(source)
    modes = await _modes(source, original)
    acls = await _permission_acls(source, original)
    root_mode = (await source.stat()).st_mode & 0o7777
    status_entry = original.get("status.json")
    if not status_entry or status_entry[0] != "file":
        raise MigrationRecordError(f"missing record status: {source}")
    try:
        status = json.loads(status_entry[1])
    except (ValueError, TypeError) as error:
        raise MigrationRecordError(f"invalid record status: {source}") from error
    if not isinstance(status, dict):
        raise MigrationRecordError(f"invalid record status: {source}")
    if "project" in status and status["project"] != project:
        raise MigrationRecordError(f"record belongs to another project: {source}")
    needs_project = "project" not in status
    status_mtime = None
    if not needs_project:
        try:
            status_mtime = (await (source / "status.json").stat()).st_mtime_ns
        except OSError as error:
            _LOG.info(
                "Cannot read modification time for %s: %s",
                source / "status.json",
                error,
            )
    prepared = dict(original)
    if needs_project:
        status["project"] = project
        prepared["status.json"] = (
            "file",
            (json.dumps(status, indent=2) + "\n").encode(),
        )

    await target.parent.mkdir(parents=True, exist_ok=True)
    if move and not await target.exists() and not await target.is_symlink():
        try:
            await source.rename(target)
        except OSError as error:
            if (
                error.errno not in {errno.EXDEV, errno.ENOTSUP}
                and getattr(error, "winerror", None) != 17
            ):
                raise
        else:
            if needs_project:
                await _replace_status(
                    target / "status.json",
                    json.dumps(status, indent=2) + "\n",
                    mode=modes["status.json"],
                )
            return _snapshot_fingerprint(original, modes, root_mode, acls)
    if sys.platform == "win32" and any(
        kind in {"link", "dirlink"} for kind, _ in prepared.values()
    ):
        raise MigrationRecordError(
            f"cannot safely verify copied Windows symlink permissions: {source}"
        )
    staging = target.parent / f".{target.name}.migration-{uuid4().hex}"
    await staging.mkdir()
    try:
        if sys.platform == "darwin" or sys.platform.startswith("linux"):
            await staging.rmdir()
            copied = await anyio.run_process(
                [
                    "/bin/cp",
                    "-a" if sys.platform.startswith("linux") else "-pR",
                    str(source),
                    str(staging),
                ],
                check=False,
            )
            if copied.returncode:
                raise MigrationRecordError(
                    f"cannot copy permissions for {source}: "
                    + copied.stderr.decode(errors="replace").strip()
                )
            if needs_project:
                await (staging / "status.json").chmod(modes["status.json"] | 0o200)
                status_content = prepared["status.json"][1]
                assert isinstance(status_content, bytes)
                await (staging / "status.json").write_bytes(status_content)
                await (staging / "status.json").chmod(modes["status.json"])
        else:
            for name, (kind, content) in sorted(
                prepared.items(), key=lambda item: (item[0].count("/"), item[0])
            ):
                entry = staging / name
                await entry.parent.mkdir(parents=True, exist_ok=True)
                if kind == "directory":
                    await entry.mkdir(exist_ok=True)
                elif kind in {"link", "dirlink"}:
                    assert isinstance(content, str)
                    await entry.symlink_to(
                        content, target_is_directory=kind == "dirlink"
                    )
                else:
                    assert isinstance(content, bytes)
                    await entry.write_bytes(content)
                    await entry.chmod(modes[name])
        for name in sorted(modes, key=lambda item: item.count("/"), reverse=True):
            if prepared[name][0] == "directory":
                await (staging / name).chmod(modes[name])
        await staging.chmod(root_mode)
        if sys.platform == "win32":
            await _copy_windows_acl(source, staging)
            for name in sorted(modes, key=lambda item: item.count("/")):
                await _copy_windows_acl(source / name, staging / name)
        if status_mtime is not None:
            try:
                actual = (await (staging / "status.json").stat()).st_mtime_ns
            except OSError as error:
                _LOG.info(
                    "Cannot read modification time for %s: %s",
                    staging / "status.json",
                    error,
                )
            else:
                if actual != status_mtime:
                    await _restore_mtime(staging / "status.json", status_mtime)
        if await _permission_acls(staging, prepared) != acls:
            raise MigrationRecordError(f"cannot preserve permissions for {source}")
        if (
            await _snapshot(source) != original
            or await _modes(source, original) != modes
            or await _permission_acls(source, original) != acls
            or (await source.stat()).st_mode & 0o7777 != root_mode
        ):
            raise MigrationRecordError(f"source changed during migration: {source}")
        if not await target.exists() and not await target.is_symlink():
            await staging.rename(target)
            return _snapshot_fingerprint(original, modes, root_mode, acls)

        existing = await _snapshot(target)
        existing_modes = await _modes(target, existing)
        existing_acls = await _permission_acls(target, existing)
        if (await target.stat()).st_mode & 0o7777 != root_mode:
            raise MigrationRecordError(f"destination permissions differ: {target}")
        if acls.get("") != existing_acls.get(""):
            raise MigrationRecordError(f"destination permissions differ: {target}")
        missing = []
        status_patch = None
        for name, entry in prepared.items():
            if name in existing_modes and modes.get(name) != existing_modes[name]:
                raise MigrationRecordError(
                    f"destination permissions differ: {target / name}"
                )
            if name in existing and acls.get(name) != existing_acls.get(name):
                raise MigrationRecordError(
                    f"destination permissions differ: {target / name}"
                )
            if name not in existing:
                missing.append(name)
            elif name == "status.json" and entry[0] == existing[name][0] == "file":
                try:
                    wanted = json.loads(entry[1])
                    present = json.loads(existing[name][1])
                    if isinstance(present, dict) and "project" not in present:
                        present["project"] = project
                        if present == wanted:
                            status_patch = present
                    if wanted != present:
                        raise MigrationRecordError(
                            f"destination status differs: {target / name}"
                        )
                except (ValueError, TypeError) as error:
                    if isinstance(error, MigrationRecordError):
                        raise
                    raise MigrationRecordError(
                        f"invalid destination status: {target}"
                    ) from error
            elif existing[name] != entry:
                raise MigrationRecordError(
                    f"destination content differs: {target / name}"
                )
        copied_directories: list[str] = []
        for name in sorted(missing, key=lambda item: (item.count("/"), item)):
            kind, content = prepared[name]
            entry = target / name
            if any(name.startswith(parent + "/") for parent in copied_directories):
                continue
            if (sys.platform == "darwin" or sys.platform.startswith("linux")) and (
                kind in {"directory", "file"}
                or (sys.platform.startswith("linux") and kind in {"link", "dirlink"})
            ):
                if await entry.exists() or await entry.is_symlink():
                    raise MigrationRecordError(
                        f"destination appeared during migration: {entry}"
                    )
                copied = await anyio.run_process(
                    [
                        "/bin/cp",
                        "-an" if sys.platform.startswith("linux") else "-pnR",
                        str(staging / name),
                        str(entry),
                    ],
                    check=False,
                )
                if copied.returncode:
                    raise MigrationRecordError(
                        f"cannot copy permissions for {entry}: "
                        + copied.stderr.decode(errors="replace").strip()
                    )
                if kind == "directory":
                    copied_directories.append(name)
                continue
            if kind == "directory":
                await entry.mkdir()
            elif kind in {"link", "dirlink"}:
                assert isinstance(content, str)
                await entry.symlink_to(content, target_is_directory=kind == "dirlink")
            else:
                assert isinstance(content, bytes)
                async with await entry.open("xb") as handle:
                    await handle.write(content)
                await entry.chmod(modes[name])
        for name in sorted(missing, key=lambda item: item.count("/"), reverse=True):
            if prepared[name][0] == "directory":
                await (target / name).chmod(modes[name])
        if sys.platform == "win32":
            for name in sorted(missing, key=lambda item: item.count("/")):
                if prepared[name][0] not in {"link", "dirlink"}:
                    await _copy_windows_acl(staging / name, target / name)
        if status_patch is not None:
            status_path = target / "status.json"
            if await status_path.read_bytes() != existing["status.json"][1]:
                raise MigrationRecordError(
                    f"destination changed during migration: {status_path}"
                )
            await _replace_status(
                status_path,
                json.dumps(status_patch, indent=2) + "\n",
                mode=(await status_path.stat()).st_mode & 0o7777,
            )
        final_snapshot = await _snapshot(target)
        final_modes = await _modes(target, final_snapshot)
        final_acls = await _permission_acls(target, final_snapshot)
        for name in modes:
            if final_modes.get(name) != modes[name] or final_acls.get(name) != acls.get(
                name
            ):
                raise MigrationRecordError(
                    f"cannot preserve permissions for {target / name}"
                )
        for name in prepared:
            if final_acls.get(name) != acls.get(name):
                raise MigrationRecordError(
                    f"cannot preserve permissions for {target / name}"
                )
        return _snapshot_fingerprint(original, modes, root_mode, acls)
    finally:
        with anyio.CancelScope(shield=True):
            if await staging.exists():
                await _remove_tree(staging)
