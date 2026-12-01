from __future__ import annotations

import importlib.metadata
from pathlib import Path

import pytest

from specle import __version__
from specle.manifest import (
    detect_installed_version,
    read_manifest_generations,
)


@pytest.mark.anyio
async def test_package_version_comes_from_distribution_metadata() -> None:
    assert __version__ == importlib.metadata.version("specle")


@pytest.mark.anyio
async def test_reads_generations_and_reports_exact_likely_and_indeterminate_matches(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "manifest"
    first = "a" * 64
    second = "b" * 64
    manifest.write_text(
        "\n".join(
            (
                f"1.0:skill/define/SKILL.md:{first}",
                f"1.0:policies/testing.md:{second}",
                f"2.0:skill/define/SKILL.md:{second}",
                f"2.0:policies/testing.md:{second}",
            )
        )
        + "\n"
    )

    generations = await read_manifest_generations(manifest)

    assert (
        detect_installed_version(
            {
                Path("skills/define/SKILL.md"): first,
                Path("policies/testing.md"): second,
            },
            generations,
        ).confidence
        == "exact"
    )
    likely = detect_installed_version(
        {Path("skills/define/SKILL.md"): first}, generations
    )
    assert (likely.version, likely.confidence, likely.matched) == ("1.0", "likely", 1)
    assert detect_installed_version({}, generations).confidence == "indeterminate"


@pytest.mark.anyio
async def test_exact_generation_wins_over_a_purely_additive_later_generation(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "manifest"
    checksum = "a" * 64
    added = "b" * 64
    manifest.write_text(
        "\n".join(
            (
                f"1.0:skill/define/SKILL.md:{checksum}",
                f"1.1:skill/define/SKILL.md:{checksum}",
                f"1.1:policies/new.md:{added}",
            )
        )
        + "\n"
    )

    detection = detect_installed_version(
        {Path("skills/define/SKILL.md"): checksum},
        await read_manifest_generations(manifest),
    )

    assert (detection.version, detection.confidence) == ("1.0", "exact")


@pytest.mark.anyio
async def test_equivalent_exact_generations_select_the_latest_release(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "manifest"
    checksum = "a" * 64
    manifest.write_text(
        "\n".join(
            (
                f"1.0:skill/define/SKILL.md:{checksum}",
                f"1.1:skill/define/SKILL.md:{checksum}",
            )
        )
        + "\n"
    )

    detection = detect_installed_version(
        {Path("skills/define/SKILL.md"): checksum},
        await read_manifest_generations(manifest),
    )

    assert (detection.version, detection.confidence) == ("1.1", "exact")


@pytest.mark.anyio
async def test_partial_detection_penalises_missing_and_mismatched_resources(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "manifest"
    first = "a" * 64
    second = "b" * 64
    third = "c" * 64
    manifest.write_text(
        "\n".join(
            (
                f"1.0:skill/define/SKILL.md:{first}",
                f"1.0:policies/testing.md:{second}",
                f"2.0:skill/define/SKILL.md:{first}",
                f"2.0:policies/extra.md:{third}",
            )
        )
        + "\n"
    )

    detection = detect_installed_version(
        {
            Path("skills/define/SKILL.md"): first,
            Path("policies/testing.md"): third,
        },
        await read_manifest_generations(manifest),
    )

    assert (detection.version, detection.confidence, detection.matched) == (
        "2.0",
        "likely",
        1,
    )
