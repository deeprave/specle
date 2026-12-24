import subprocess
from collections.abc import Iterable
from pathlib import Path

import pytest

from specle import inventory
from specle.inventory import SkillMetadataError


@pytest.mark.anyio
async def test_triage_and_resolve_accept_early_decision_points() -> None:
    skills = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    decision_points = {
        "defined",
        "estimated",
        "designed",
        "planned",
        "distilled",
        "spiking",
        "building",
        "verified",
        "approved",
    }

    for name in ("triage", "resolve"):
        lifecycle = _metadata(skills / name / "SKILL.md").lifecycle
        assert lifecycle is not None
        assert decision_points <= set(lifecycle.accepts)


@pytest.mark.anyio
async def test_reads_managed_skill_metadata(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        """---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
requires:
  - onboard
  - define
---

# Sample
"""
    )

    metadata = _metadata(skill)

    assert metadata.name == "sample"
    assert metadata.specle_group == "Planning"
    assert metadata.description == "A test skill."
    assert metadata.usage == "Use this test skill for metadata coverage."
    assert metadata.requires == ("onboard", "define")


@pytest.mark.anyio
async def test_rejects_a_non_regular_skill_file_before_reading_it(
    tmp_path: Path,
) -> None:
    skill = tmp_path / "skills" / "sample" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.symlink_to(tmp_path, target_is_directory=True)

    with pytest.raises(SkillMetadataError, match="not a regular file"):
        await inventory.scan_managed_inventory(tmp_path)


@pytest.mark.anyio
async def test_every_packaged_skill_declares_a_specle_group() -> None:
    source_root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"

    metadata = [_metadata(path) for path in source_root.glob("*/SKILL.md")]

    assert metadata
    assert all(skill.specle_group for skill in metadata)


def test_packaged_inventory_includes_convert_sdd() -> None:
    source_root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"

    names = {path.parent.name for path in source_root.glob("*/SKILL.md")}

    assert "convert" in names


def test_pause_spec_declares_atomic_primary_worktree_recovery_contract() -> None:
    source_root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    skill = source_root / "pause" / "SKILL.md"

    metadata = _metadata(skill)
    contents = skill.read_text()

    assert metadata.name == "pause"
    assert "primary worktree" in contents
    assert "`*.tmp`" in contents
    assert "`.paused.json`" in contents
    assert "Atomically rename" in contents
    assert "A clean worktree is a valid no-stash pause." in contents
    assert "never discard, reset, clean, force-switch" in contents
    assert "first_build_at" in contents
    assert "sole authority for locally active sidecars" in contents
    assert "`saved_status`" in contents
    assert "`restart_spec`" in contents
    assert (
        "Do not inspect relationship metadata to add, exclude, or unlink a sidecar."
        in contents
    )
    assert "Alternate worktrees are unsupported" in contents
    assert "`operation-locks` workflow" in contents
    assert (source_root.parent / "workflows" / "operation-locks.md").is_file()


def test_pause_marker_files_are_ignored_in_a_disposable_git_worktree(
    tmp_path: Path,
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    specle = tmp_path / ".specle"
    specle.mkdir()
    source_ignore = Path(__file__).parents[1] / ".specle" / ".gitignore"
    (specle / ".gitignore").write_text(source_ignore.read_text())
    marker = specle / "changes" / "example" / ".paused.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}")

    result = subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "check-ignore",
            "-q",
            str(marker.relative_to(tmp_path)),
        ],
        check=False,
    )

    assert result.returncode == 0


def test_activate_skill_declares_marker_first_parent_owned_recovery_contract() -> None:
    source_root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    contents = (source_root / "activate" / "SKILL.md").read_text()

    assert "Before ordinary activation preflight" in contents
    assert "change records paused sidecars in `sidecars`" in contents
    assert "associated sidecar names its parent in `change`" in contents
    assert "`detached_sidecars`" in contents
    assert "without reading or applying the change's ref" in contents
    assert "Resolve conflicts in favour of the separately developed sidecar" in contents
    assert "without replacing any already active sidecar" in contents
    lifecycle = _metadata(source_root / "activate" / "SKILL.md").lifecycle
    assert lifecycle is not None
    assert {
        "building",
        "verified",
        "approved",
        "committed",
        "review-findings",
        "triaged",
        "complete",
        "cancelled",
    } <= set(lifecycle.accepts)
    assert "refresh `origin/main`" in contents
    assert "A parent with no recorded ref is a valid clean resume." in contents
    assert "resolve, abort, or explicitly restart" in contents
    assert "Do not partially restore a parent-owned set" in contents
    assert (
        "Do not consult relationship metadata to add or exclude a sidecar." in contents
    )


def test_convert_sdd_skill_declares_safe_conversion_contract() -> None:
    skill = (
        Path(__file__).parents[1]
        / "src"
        / "specle"
        / "blueprints"
        / "skills"
        / "convert"
        / "SKILL.md"
    )

    metadata = _metadata(skill)
    contents = skill.read_text()

    assert metadata.name == "convert"
    assert "convert <sdd>" in contents
    for identifier in (
        "spec-kit",
        "openspec",
        "kiro",
        "tessl",
        "gsd",
        "superpowers",
        "bmad-method",
    ):
        assert f"`{identifier}`" in contents
    assert "unknown SDD" in contents
    assert "uncommitted changes" in contents
    assert "hierarchy" in contents
    assert "references/" in contents
    assert "source-reported" in contents
    assert ".specle/capability/" in contents
    assert "unchecked tasks" in contents
    assert "completed or task-complete" in contents
    assert "task-complete eligibility takes precedence" in contents
    assert "Create an absent approved target" in contents
    assert "compatible existing approved target" in contents
    assert "Fully retained" in contents
    assert "sparse archives" in contents
    assert "applicable ignore rule" in contents
    assert "Do not establish competing active specification systems." in contents


@pytest.mark.anyio
async def test_lifecycle_owners_declare_lifecycle_metadata() -> None:
    project_root = Path(__file__).parents[1]
    source_root = project_root / "src" / "specle" / "blueprints" / "skills"
    lifecycle_owners = {
        "activate",
        "build",
        "cancel",
        "commit",
        "complete",
        "design",
        "estimate",
        "resolve",
        "review",
        "revise",
        "define",
        "tasks",
        "triage",
        "verify",
    }

    metadata = {
        skill.name: skill
        for skill in (_metadata(path) for path in source_root.glob("*/SKILL.md"))
    }

    assert lifecycle_owners <= metadata.keys()
    assert all(metadata[name].lifecycle is not None for name in lifecycle_owners)


@pytest.mark.anyio
async def test_cancel_skill_transitions_every_active_state_to_cancelled() -> None:
    project_root = Path(__file__).parents[1]
    skill = _metadata(
        project_root
        / "src"
        / "specle"
        / "blueprints"
        / "skills"
        / "cancel"
        / "SKILL.md"
    )

    assert skill.lifecycle is not None
    assert skill.lifecycle.accepts == (
        "defined",
        "estimated",
        "designed",
        "planned",
        "distilled",
        "spiking",
        "paused",
        "building",
        "verified",
        "approved",
        "committed",
        "review-findings",
        "triaged",
        "complete",
        "cancelled",
    )
    assert {
        transition.source.status for transition in skill.lifecycle.transitions
    } == set(skill.lifecycle.accepts)
    assert {transition.target.status for transition in skill.lifecycle.transitions} == {
        "cancelled"
    }
    assert skill.lifecycle.terminal == ("cancelled",)


def test_cancel_guidance_cleans_up_before_archiving() -> None:
    source = Path(__file__).parents[1] / "src/specle/blueprints/skills/cancel/SKILL.md"
    contents = source.read_text()
    assert (
        "Cancellation is available at any status, including paused, without activation"
        in contents
    )
    assert "ask the user to decide before removing or overwriting anything" in contents
    assert "preserve its identity, story and plan files exactly as they are" in contents
    assert (
        contents.index("Remove the exact change-owned stash")
        < contents.index("write `cancelled`, `updated_at` and `cancelled_at` durably")
        < contents.index("Then remove the temporary snapshot")
    )


@pytest.mark.anyio
async def test_active_managed_skill_metadata_matches_its_blueprint() -> None:
    project_root = Path(__file__).parents[1]
    source_root = project_root / "src" / "specle" / "blueprints" / "skills"
    active_root = project_root / ".agents" / "skills"

    source = _metadata_by_directory(source_root.glob("*/SKILL.md"))
    active = _metadata_by_directory(
        path
        for path in active_root.glob("*/SKILL.md")
        if inventory._has_specle_managed_text(path.read_text())
    )

    assert active == source


@pytest.mark.anyio
async def test_rejects_missing_description_or_usage(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: sample
specle_managed: true
specle_group: Planning
---
"""
    )

    with pytest.raises(SkillMetadataError, match="description"):
        _metadata(skill)


@pytest.mark.anyio
async def test_reads_cancelled_terminal_lifecycle_metadata(tmp_path: Path) -> None:
    skill = tmp_path / "cancel" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: cancel
specle_managed: true
specle_group: Integration
description: Cancel one active change.
usage: Use with an explicit change name.
lifecycle:
  accepts:
    - defined
  transitions:
    - from: defined
      to: cancelled
  terminal:
    - cancelled
---
"""
    )

    metadata = _metadata(skill)

    assert metadata.lifecycle is not None
    assert metadata.lifecycle.terminal == ("cancelled",)


@pytest.mark.anyio
async def test_discovers_every_valid_skill_and_rejects_mismatched_names(
    tmp_path: Path,
) -> None:
    skills_root = tmp_path / "skills"
    valid = skills_root / "valid" / "SKILL.md"
    valid.parent.mkdir(parents=True)
    valid.write_text(
        """---
name: valid
description: Valid skill.
usage: Use for discovery tests.
specle_managed: true
specle_group: Planning
---
"""
    )
    invalid = skills_root / "wrong-name" / "SKILL.md"
    invalid.parent.mkdir()
    invalid.write_text(
        """---
name: different
description: Invalid skill.
usage: Use for discovery tests.
specle_managed: true
specle_group: Planning
---
"""
    )

    with pytest.raises(SkillMetadataError, match="does not match"):
        await _distribution_skills(skills_root.parent)


@pytest.mark.anyio
async def test_discovers_only_marked_installed_skills(tmp_path: Path) -> None:
    target = tmp_path / "project"
    marked = target / ".agents" / "skills" / "managed" / "SKILL.md"
    external = target / ".agents" / "skills" / "external" / "SKILL.md"
    marked.parent.mkdir(parents=True)
    external.parent.mkdir(parents=True)
    marked.write_text(
        """---
name: managed
description: Managed test skill.
usage: Use for installed inventory tests.
specle_managed: true
specle_group: Planning
---
"""
    )
    external.write_text("# External skill\n")

    skills = await _installed_skills(target)

    assert [skill.name for skill in skills] == ["managed"]


@pytest.mark.parametrize("target_name", ("directory", "missing"))
@pytest.mark.anyio
async def test_rejects_a_non_regular_candidate_installed_skill_file(
    tmp_path: Path, target_name: str
) -> None:
    target = tmp_path / "project"
    valid = target / ".agents" / "skills" / "managed" / "SKILL.md"
    invalid = target / ".agents" / "skills" / "invalid" / "SKILL.md"
    valid.parent.mkdir(parents=True)
    invalid.parent.mkdir(parents=True)
    valid.write_text(
        """---
name: managed
description: Managed test skill.
usage: Use for installed inventory tests.
specle_managed: true
specle_group: Planning
---
"""
    )
    target_path = tmp_path / target_name
    if target_name == "directory":
        target_path.mkdir()
    invalid.symlink_to(target_path, target_is_directory=True)

    with pytest.raises(SkillMetadataError, match="not a regular file"):
        await _installed_skills(target)


@pytest.mark.anyio
async def test_rejects_invalid_marked_installed_skill(tmp_path: Path) -> None:
    target = tmp_path / "project"
    skill = target / ".agents" / "skills" / "managed" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        """---
name: managed
specle_managed: true
specle_group: Planning
unknown: value
---
"""
    )

    with pytest.raises(SkillMetadataError, match="invalid frontmatter"):
        await _installed_skills(target)


@pytest.mark.parametrize(
    ("frontmatter", "message"),
    [
        ("unknown: value", "unexpected key"),
        ("name: [sample]", "disallowed"),
        ("requires: sample", "invalid frontmatter"),
    ],
)
@pytest.mark.anyio
async def test_rejects_invalid_schema_frontmatter(
    tmp_path: Path, frontmatter: str, message: str
) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        f"""---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
{frontmatter}
---
"""
    )

    with pytest.raises(SkillMetadataError, match=message) as error:
        _metadata(skill)

    assert str(skill) in str(error.value)


@pytest.mark.anyio
async def test_omitted_requires_has_no_dependencies(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
---
"""
    )

    assert _metadata(skill).requires == ()


@pytest.mark.anyio
async def test_reads_lifecycle_declarations(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
lifecycle:
  accepts:
    - defined
  transitions:
    - from: defined
      to: estimated
      next: design
    - from:
        status: planned
        kind: bugfix
      to: building
      next: verify
---
"""
    )

    lifecycle = _metadata(skill).lifecycle

    assert lifecycle is not None
    assert lifecycle.accepts == ("defined",)
    assert lifecycle.transitions[0].source.status == "defined"
    assert lifecycle.transitions[0].next_skill == "design"
    assert lifecycle.transitions[1].source.kind == "bugfix"


@pytest.mark.anyio
async def test_rejects_an_unknown_lifecycle_status(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
lifecycle:
  terminal:
    - abandoned
---
"""
    )

    with pytest.raises(SkillMetadataError, match="invalid frontmatter"):
        _metadata(skill)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("name", "Sample", "invalid skill name"),
        ("description", "''", "empty required metadata value"),
    ],
)
@pytest.mark.anyio
async def test_rejects_invalid_required_metadata_values(
    tmp_path: Path, field: str, value: str, message: str
) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    fields = {
        "name": "sample",
        "description": "A test skill.",
        "usage": "Use this test skill for metadata coverage.",
        "specle_group": "Planning",
    }
    fields[field] = value
    skill.write_text(
        "---\n"
        + "\n".join(f"{key}: {item}" for key, item in fields.items())
        + "\n---\n"
    )

    with pytest.raises(SkillMetadataError, match=message):
        _metadata(skill)


@pytest.mark.anyio
async def test_rejects_an_invalid_required_skill_name(tmp_path: Path) -> None:
    skill = tmp_path / "sample" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(
        """---
name: sample
description: A test skill.
usage: Use this test skill for metadata coverage.
specle_managed: true
specle_group: Planning
requires:
  - Invalid
---
"""
    )

    with pytest.raises(SkillMetadataError, match="invalid required skill name"):
        _metadata(skill)


def _metadata_by_directory(
    paths: Iterable[Path],
) -> dict[str, tuple[str, str, str, str, tuple[str, ...], object | None]]:
    return {
        skill.path.parent.name: (
            skill.name,
            skill.specle_group,
            skill.description,
            skill.usage,
            skill.requires,
            skill.lifecycle,
        )
        for skill in (_metadata(path) for path in paths)
    }


def _metadata(path: Path) -> inventory.SkillMetadata:
    return inventory._read_skill_metadata(path, path.read_text())


async def _distribution_skills(root: Path) -> tuple[inventory.SkillMetadata, ...]:
    return tuple(
        record.metadata
        for record in (await inventory.scan_managed_inventory(root)).skills
    )


async def _installed_skills(target: Path) -> tuple[inventory.SkillMetadata, ...]:
    return await _distribution_skills(target / ".agents")
