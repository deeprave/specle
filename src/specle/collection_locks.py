"""Portable shared and exclusive locks on stable collection files."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import anyio

if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class _Overlapped(ctypes.Structure):
        _fields_ = [
            ("internal", ctypes.c_void_p),
            ("internal_high", ctypes.c_void_p),
            ("offset", wintypes.DWORD),
            ("offset_high", wintypes.DWORD),
            ("event", wintypes.HANDLE),
        ]

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.LockFileEx.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(_Overlapped),
    ]
    _kernel.LockFileEx.restype = wintypes.BOOL

    def _try_lock(fd: int, *, exclusive: bool) -> bool:
        flags = 1 | (2 if exclusive else 0)
        overlap = _Overlapped()
        if _kernel.LockFileEx(
            msvcrt.get_osfhandle(fd), flags, 0, 1, 0, ctypes.byref(overlap)
        ):
            return True
        error = ctypes.get_last_error()
        if error == 33:
            return False
        raise ctypes.WinError(error)
else:
    import fcntl

    def _try_lock(fd: int, *, exclusive: bool) -> bool:
        try:
            fcntl.flock(
                fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB
            )
            return True
        except BlockingIOError:
            return False


@asynccontextmanager
async def collection_lock(path: Path, *, exclusive: bool) -> AsyncGenerator[None]:
    """Hold a shared or exclusive OS lock until the file is closed."""
    async with await anyio.open_file(path, "a+b") as lock_file:
        while not _try_lock(lock_file.wrapped.fileno(), exclusive=exclusive):
            await anyio.sleep(0.05)
        yield


@asynccontextmanager
async def locked_update_file(path: Path) -> AsyncGenerator[anyio.AsyncFile[bytes]]:
    """Lock the file itself and yield a handle usable for in-place updates."""
    try:
        handle = await anyio.open_file(path, "x+b")
    except FileExistsError:
        handle = await anyio.open_file(path, "r+b")
    async with handle:
        while not _try_lock(handle.wrapped.fileno(), exclusive=True):
            await anyio.sleep(0.05)
        yield handle
