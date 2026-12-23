"""Short-lived process-held locks for coordinated change operations."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
from contextlib import AsyncExitStack
from functools import partial
from pathlib import Path

import anyio
from filelock import AsyncFileLock

from specle.change_record import is_change_name
from specle.collection_locks import collection_lock
from specle.paths import CollectionName, SpeclePaths, ensure_control_ignores


class ChangeLockError(ValueError):
    """A change operation lock could not be acquired or released."""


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
        print(os.getpid(), flush=True)
        # The caller must see EOF even while this process remains alive.
        devnull = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull, sys.stdout.fileno())
            os.dup2(devnull, sys.stderr.fileno())
        finally:
            os.close(devnull)
        await anyio.sleep(timeout)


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
            start_new_session=os.name != "nt",
        )
    )
    try:
        assert process.stdout is not None
        message = await anyio.to_thread.run_sync(
            process.stdout.readline, abandon_on_cancel=True
        )
        text = message.decode("ascii").strip()
        if not text.isdecimal():
            assert process.stderr is not None
            detail = (
                (await anyio.to_thread.run_sync(process.stderr.read)).decode().strip()
            )
            await anyio.to_thread.run_sync(process.wait)
            raise ChangeLockError(detail or "unable to acquire change locks")
        process.stdout.close()
        assert process.stderr is not None
        process.stderr.close()
        threading.Thread(target=process.wait, daemon=True).start()
        return int(text)
    except BaseException:
        if process.poll() is None:
            process.terminate()
            await anyio.to_thread.run_sync(process.wait, abandon_on_cancel=True)
        raise


def unlock_holder(pid: int) -> None:
    """Signal the process holding an operation lock."""
    if pid <= 0:
        raise ChangeLockError("holder PID must be positive")
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError as error:
        raise ChangeLockError(f"cannot signal lock holder {pid}: {error}") from error
