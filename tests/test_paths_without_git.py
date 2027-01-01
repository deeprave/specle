"""Standalone projects remain usable when the Git executable is unavailable."""

from pathlib import Path

import anyio
import pytest

from specle.paths import ControlDirectoryError, SpeclePaths, project_name


@pytest.mark.anyio
async def test_standalone_project_resolves_without_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def missing_git(*args: object, **kwargs: object) -> object:
        raise FileNotFoundError("git")

    monkeypatch.setattr(anyio, "run_process", missing_git)
    assert (await SpeclePaths.resolve(tmp_path)).root == tmp_path / ".specle"
    assert await project_name(tmp_path) == tmp_path.name


@pytest.mark.anyio
async def test_git_metadata_requires_git_to_resolve_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    await (anyio.Path(tmp_path) / ".git").mkdir()

    async def missing_git(*args: object, **kwargs: object) -> object:
        raise FileNotFoundError("git")

    monkeypatch.setattr(anyio, "run_process", missing_git)
    with pytest.raises(ControlDirectoryError, match="Git"):
        await SpeclePaths.resolve(tmp_path)
