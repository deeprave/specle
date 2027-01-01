"""Short-lived process-held locks for coordinated change operations."""

from __future__ import annotations

import json
import logging
import math
import os
import signal
import subprocess
import sys
import threading
import time
from contextlib import AsyncExitStack
from functools import partial
from pathlib import Path

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name
from specle.collection_locks import collection_lock
from specle.file_writing import replace_text
from specle.paths import CollectionName, SpeclePaths, ensure_control_ignores

_UNLOCK_GRACE_SECONDS = 10.0
_UNLOCK_FALLBACK_SECONDS = 40.0
_LOG = logging.getLogger(__name__)
_TRACE = 5


class ChangeLockError(ValueError):
    """A change operation lock could not be acquired or released."""


async def _holder_exists(pid: int) -> bool:
    """Check process existence without sending a terminating signal on Windows."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        handle = kernel.OpenProcess(0x00100000, False, pid)
        if not handle:
            error = ctypes.get_last_error()
            if error == 87:
                return False
            raise OSError(error, "cannot inspect lock holder")
        try:
            result = kernel.WaitForSingleObject(handle, 0)
            if result == 0:
                return False
            if result == 258:
                return True
            raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel.CloseHandle(handle)
    if sys.platform.startswith("linux"):
        try:
            stat = await anyio.Path(f"/proc/{pid}/stat").read_text()
            if stat.rsplit(") ", 1)[1].split()[0] in {"Z", "X"}:
                return False
        except (OSError, UnicodeError, IndexError):
            pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def parse_duration(value: str) -> int:
    """Parse a positive duration in seconds."""
    raw = value.removesuffix("s")
    if not raw.isascii() or not raw.isdecimal():
        raise ChangeLockError("timeout must be a positive number of seconds")
    try:
        duration = int(raw)
    except ValueError as error:
        raise ChangeLockError("timeout must be a positive number of seconds") from error
    if duration < 1:
        raise ChangeLockError("timeout must be a positive number of seconds")
    return duration


async def hold_locks(
    workspace: Path,
    names: list[str],
    timeout: int,
    collections: list[str] | None = None,
    skip_ignores: bool = False,
) -> None:
    """Acquire locks, report the holder PID, then hold until expiry."""
    collections = collections or []
    if any(
        name not in {"changes", "archive", "capability", "context"}
        for name in collections
    ):
        raise ChangeLockError("invalid collection name")
    if (not names and not collections) or any(
        not is_change_name(name) for name in names
    ):
        raise ChangeLockError("invalid change name")
    runtime = anyio.Path((await SpeclePaths.resolve(workspace)).root)
    if not await runtime.is_dir():
        raise ChangeLockError("Specle runtime directory is unavailable")
    if not skip_ignores:
        await ensure_control_ignores(Path(runtime))
    directory = runtime / CollectionName.CHANGES
    required = set(collections)
    if names:
        required.add(CollectionName.CHANGES)
    for name in sorted(required - {"context"}):
        await (runtime / name).mkdir(parents=True, exist_ok=True)
    async with AsyncExitStack() as stack:
        try:
            with anyio.fail_after(timeout):
                modes = {name: True for name in collections}
                if names:
                    modes.setdefault(CollectionName.CHANGES, False)
                for name in sorted(modes):
                    await stack.enter_async_context(
                        collection_lock(
                            Path(
                                runtime / "context.lock"
                                if name == "context"
                                else runtime / name / ".lock"
                            ),
                            exclusive=modes[name],
                        )
                    )
                for name in sorted(set(names)):
                    lock = AsyncFileLock(
                        str(directory / f"{name}.lock"),
                        timeout=-1,
                        run_in_executor=False,
                        preserve_lock_file=True,
                        fallback_to_soft=False,
                    )
                    await stack.enter_async_context(lock)
        except TimeoutError as error:
            raise ChangeLockError("timed out acquiring change locks") from error
        acquired = time.monotonic()
        print(f"{os.getpid()} {acquired}", flush=True)
        # The caller must see EOF even while this process remains alive.
        devnull = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull, sys.stdout.fileno())
            os.dup2(devnull, sys.stderr.fileno())
        finally:
            os.close(devnull)
        await anyio.sleep(timeout)
    description = ", ".join(
        [*(f"collection:{x}" for x in collections), *(f"change:{x}" for x in names)]
    )
    _LOG.log(
        _TRACE,
        "lock hold expired: %s holder=%s elapsed=%.3fs timeout=%ss",
        description,
        os.getpid(),
        time.monotonic() - acquired,
        timeout,
    )
    try:
        await (runtime / f".lock-holder-{os.getpid()}.json").unlink(missing_ok=True)
    except OSError as error:
        _LOG.log(_TRACE, "lock holder metadata cleanup failed: %s", error)


async def start_holder(
    workspace: Path,
    names: list[str],
    timeout: int,
    collections: list[str] | None = None,
    *,
    skip_ignores: bool = False,
) -> int:
    """Start the internal holder and wait for its acquisition result."""
    collections = collections or []
    if (not names and not collections) or any(
        not is_change_name(name) for name in names
    ):
        raise ChangeLockError("invalid change name")
    started = time.monotonic()
    description = ", ".join(
        [*(f"collection:{x}" for x in collections), *(f"change:{x}" for x in names)]
    )
    _LOG.log(
        _TRACE,
        "lock acquisition requested: %s acquisition_timeout=%ss hold_timeout=%ss",
        description,
        timeout,
        timeout,
    )
    child_env = os.environ.copy()
    child_env.pop("SPECLE_CHILD_TRACE_FILE", None)
    if _LOG.isEnabledFor(_TRACE):
        for handler in logging.getLogger().handlers:
            if isinstance(handler, logging.FileHandler):
                child_env["SPECLE_CHILD_TRACE_FILE"] = handler.baseFilename
                break
    process = await anyio.to_thread.run_sync(
        partial(
            subprocess.Popen,
            [
                sys.executable,
                "-P",
                "-m",
                "specle.lock_holder",
                *(["--skip-ignores"] if skip_ignores else []),
                str(timeout),
                ",".join(collections),
                *names,
            ],
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=child_env,
            start_new_session=os.name != "nt",
        )
    )
    try:
        assert process.stdout is not None
        message = await anyio.to_thread.run_sync(
            process.stdout.readline, abandon_on_cancel=True
        )
        fields = message.decode("ascii").strip().split()
        if len(fields) != 2 or not fields[0].isdecimal():
            assert process.stderr is not None
            detail = (
                (await anyio.to_thread.run_sync(process.stderr.read)).decode().strip()
            )
            await anyio.to_thread.run_sync(process.wait)
            raise ChangeLockError(detail or "unable to acquire change locks")
        process.stdout.close()
        assert process.stderr is not None
        process.stderr.close()
        pid = int(fields[0])
        root = anyio.Path((await SpeclePaths.resolve(workspace)).root)
        try:
            acquired = float(fields[1])
        except ValueError as error:
            raise ChangeLockError("invalid lock holder acquisition time") from error
        if not math.isfinite(acquired):
            raise ChangeLockError("invalid lock holder acquisition time")
        metadata = root / f".lock-holder-{pid}.json"
        await replace_text(
            metadata,
            json.dumps(
                {
                    "pid": pid,
                    "acquired_at": acquired,
                    "expires_at": acquired + timeout,
                    "description": description,
                    "timeout": timeout,
                }
            )
            + "\n",
        )
        if time.monotonic() >= acquired + timeout:
            await metadata.unlink(missing_ok=True)
            raise ChangeLockError(
                "lock holder expired before acquisition could be reported"
            )
        _LOG.log(
            _TRACE,
            "lock acquisition acquired: %s holder=%s elapsed=%.3fs timeout=%ss",
            description,
            pid,
            acquired - started,
            timeout,
        )
        threading.Thread(target=process.wait, daemon=True).start()
        return pid
    except BaseException as error:
        _LOG.log(
            _TRACE,
            "lock acquisition failed: %s elapsed=%.3fs timeout=%ss outcome=%s",
            description,
            time.monotonic() - started,
            timeout,
            error,
        )
        if process.poll() is None:
            process.terminate()
            await anyio.to_thread.run_sync(process.wait, abandon_on_cancel=True)
        raise


async def _remove_holder_metadata(metadata: anyio.Path | None) -> None:
    if metadata is not None:
        try:
            await metadata.unlink(missing_ok=True)
        except OSError as error:
            _LOG.log(_TRACE, "lock holder metadata cleanup failed: %s", error)


async def unlock_holder(pid: int, workspace: Path | None = None) -> None:
    """Request release and wait for the holder to exit, even if signalling fails."""
    if pid <= 0:
        raise ChangeLockError("holder PID must be positive")
    deadline = time.monotonic() + _UNLOCK_FALLBACK_SECONDS
    record = {}
    metadata = None
    try:
        root = anyio.Path((await SpeclePaths.resolve(workspace or Path.cwd())).root)
        metadata = root / f".lock-holder-{pid}.json"
        record = json.loads(await metadata.read_text())
        if (
            record.get("pid") == pid
            and isinstance(record.get("expires_at"), (int, float))
            and math.isfinite(record["expires_at"])
        ):
            deadline = (
                max(time.monotonic(), record["expires_at"]) + _UNLOCK_GRACE_SECONDS
            )
    except (OSError, ValueError, AttributeError):
        record = {}
    signal_error: OSError | None = None
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        _LOG.log(_TRACE, "lock hold exited: holder=%s elapsed=unknown", pid)
        await _remove_holder_metadata(metadata)
        return
    except OSError as error:
        signal_error = error
    inspection_error = None
    while True:
        try:
            exists = await _holder_exists(pid)
            inspection_error = None
        except OSError as error:
            inspection_error = error
            exists = True
        if not exists:
            acquired = record.get("acquired_at")
            held = (
                f"{time.monotonic() - acquired:.3f}s"
                if isinstance(acquired, (int, float))
                else "unknown"
            )
            _LOG.log(
                _TRACE,
                "lock hold exited: %s holder=%s elapsed=%s signal=%s",
                record.get("description", "unknown"),
                pid,
                held,
                "failed" if signal_error else "sent",
            )
            await _remove_holder_metadata(metadata)
            return
        if time.monotonic() >= deadline:
            _LOG.log(
                _TRACE,
                "lock hold wait timed out: %s holder=%s",
                record.get("description", "unknown"),
                pid,
            )
            detail = f"; signalling failed: {signal_error}" if signal_error else ""
            if inspection_error:
                detail += f"; process check failed: {inspection_error}"
            raise ChangeLockError(
                f"lock holder {pid} did not exit before the unlock timeout{detail}"
            )
        await anyio.sleep(min(0.05, max(0, deadline - time.monotonic())))
