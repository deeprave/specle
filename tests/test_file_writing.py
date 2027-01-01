"""File replacement preserves the supplied bytes across operating systems."""

from pathlib import Path

import anyio
import pytest

from specle.file_writing import replace_text


@pytest.mark.anyio
async def test_replace_text_preserves_line_endings(tmp_path: Path) -> None:
    file = anyio.Path(tmp_path / "guidance.md")
    content = "first\nsecond\r\nthird\n"

    await replace_text(file, content)

    assert await file.read_bytes() == content.encode("utf-8")
