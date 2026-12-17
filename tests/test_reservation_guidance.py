"""Exercise distribution of reservation guidance into a project."""

from pathlib import Path

import anyio
import pytest

from specle.inventory import initialise_distribution

BLUEPRINTS = Path(__file__).parents[1] / "src" / "specle" / "blueprints"


@pytest.mark.anyio
async def test_install_distributes_reservation_guidance_and_ignores_records(
    tmp_path: Path,
) -> None:
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    await initialise_distribution(BLUEPRINTS, tmp_path)

    for relative in (
        "policies/reservation.md",
        "skills/activate/SKILL.md",
        "skills/pause-spec/SKILL.md",
        "skills/cancel/SKILL.md",
        "skills/complete/SKILL.md",
        "skills/session/SKILL.md",
    ):
        source = anyio.Path(BLUEPRINTS) / relative
        installed = anyio.Path(tmp_path) / ".agents" / relative
        assert await installed.read_bytes() == await source.read_bytes()

    await anyio.run_process(
        [
            "git",
            "-C",
            str(tmp_path),
            "check-ignore",
            "-q",
            ".specle/specs/example/.reservation.json",
        ]
    )
