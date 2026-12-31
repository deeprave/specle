"""Shared asynchronous file replacement helpers."""

from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

import anyio

from specle.collection_locks import locked_update_file


async def update_locked_text(
    path: anyio.Path, transform: Callable[[str], str | None]
) -> None:
    """Update a text file in place after locking and rereading it."""
    await path.parent.mkdir(parents=True, exist_ok=True)
    async with locked_update_file(Path(path)) as handle:
        existing = (await handle.read()).decode("utf-8")
        updated = transform(existing)
        if updated is not None and updated != existing:
            await handle.seek(0)
            await handle.write(updated.encode("utf-8"))
            await handle.truncate()
            await handle.flush()


async def replace_text(
    path: anyio.Path, contents: str, *, mode: int | None = None
) -> None:
    """Write a temporary sibling and atomically replace the destination."""
    temporary = None
    try:
        for _ in range(10):
            candidate = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
            try:
                handle = await candidate.open("x", encoding="utf-8", newline="")
            except FileExistsError:
                continue
            temporary = candidate
            async with handle:
                await handle.write(contents)
            break
        else:
            raise OSError(f"unable to create temporary file: {path}")
        if mode is not None:
            await temporary.chmod(mode)
        await temporary.replace(path)
    finally:
        if temporary is not None:
            with anyio.CancelScope(shield=True):
                await temporary.unlink(missing_ok=True)
