from __future__ import annotations

import importlib.metadata

import pytest

from specle import __version__


@pytest.mark.anyio
async def test_package_version_comes_from_distribution_metadata() -> None:
    assert __version__ == importlib.metadata.version("specle")
