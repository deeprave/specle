"""Shared asynchronous file replacement helpers."""

from uuid import uuid4

import anyio


async def replace_text(
    path: anyio.Path, contents: str, *, mode: int | None = None
) -> None:
    """Write a temporary sibling and atomically replace the destination."""
    temporary = None
    try:
        for _ in range(10):
            candidate = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
            try:
                handle = await candidate.open("x", encoding="utf-8")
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
