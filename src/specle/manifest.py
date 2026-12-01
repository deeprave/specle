"""Append-only release provenance manifest helpers."""

from __future__ import annotations

import re
from pathlib import Path

import anyio

from specle.update_models import ManifestGeneration, VersionDetection

_LINE = re.compile(
    r"(?P<version>[A-Za-z0-9][A-Za-z0-9.+-]*):"
    r"(?P<path>skill/[a-z][a-z0-9-]*/[^:\n]+|policies/[^:\n]+):"
    r"(?P<checksum>[0-9a-f]{64})"
)


class ManifestError(ValueError):
    """Raised when a release manifest cannot be safely constructed."""


async def _read_manifest_lines(path: anyio.Path) -> tuple[str, ...]:
    if not await path.exists():
        return ()
    try:
        lines = tuple(line for line in (await path.read_text()).splitlines() if line)
    except (OSError, UnicodeDecodeError) as error:
        raise ManifestError(f"unable to read manifest: {path}") from error
    identities: set[tuple[str, str]] = set()
    for line in lines:
        identity = _line_identity(line)
        if identity in identities:
            raise ManifestError(f"duplicate manifest entry {identity}")
        identities.add(identity)
    return lines


async def read_manifest_generations(
    path: Path,
) -> tuple[ManifestGeneration, ...]:
    """Asynchronously read complete release inventories."""
    return _manifest_generations(await _read_manifest_lines(anyio.Path(path)))


def _manifest_generations(
    lines: tuple[str, ...],
) -> tuple[ManifestGeneration, ...]:
    grouped: dict[str, dict[Path, str]] = {}
    for line in lines:
        match = _LINE.fullmatch(line)
        if match is None:
            raise ManifestError(f"invalid manifest line: {line!r}")
        version = match.group("version")
        manifest_path = Path(match.group("path"))
        if manifest_path.parts[0] == "skill":
            deployed = Path("skills", *manifest_path.parts[1:])
        else:
            deployed = manifest_path
        grouped.setdefault(version, {})[deployed] = match.group("checksum")
    return tuple(
        ManifestGeneration(version, resources) for version, resources in grouped.items()
    )


def detect_installed_version(
    installed: dict[Path, str], generations: tuple[ManifestGeneration, ...]
) -> VersionDetection:
    """Identify the best-supported manifest generation for installed checksums."""
    exact = [
        generation
        for generation in generations
        if dict(generation.resources) == installed
    ]
    if exact:
        generation = exact[-1]
        return VersionDetection(
            generation.version, "exact", len(installed), len(installed)
        )
    scores = []
    for generation in generations:
        expected = generation.resources
        shared_paths = installed.keys() & expected.keys()
        matched = sum(installed[path] == expected[path] for path in shared_paths)
        mismatched = len(shared_paths) - matched
        missing = len(expected.keys() - installed.keys())
        unexpected = len(installed.keys() - expected.keys())
        scores.append((generation, (matched, -mismatched, -missing, -unexpected)))
    if not scores:
        return VersionDetection(None, "indeterminate", 0, len(installed))
    best_score = max(score for _, score in scores)
    best = [generation for generation, score in scores if score == best_score]
    matched = best_score[0]
    if matched == 0 or len(best) != 1:
        return VersionDetection(None, "indeterminate", matched, len(installed))
    generation = best[0]
    return VersionDetection(
        generation.version,
        "likely",
        matched,
        len(installed),
    )


def _line_identity(line: str) -> tuple[str, str]:
    match = _LINE.fullmatch(line)
    if match is None:
        raise ManifestError(f"invalid manifest line: {line!r}")
    return match.group("version"), match.group("path")
