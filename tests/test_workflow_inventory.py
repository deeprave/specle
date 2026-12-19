from pathlib import Path

import anyio
import pytest

from specle.inventory import SkillMetadataError, scan_managed_inventory


@pytest.mark.anyio
async def test_inventory_discovers_managed_workflows_and_preserves_user_documents(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path)
    await (root / "skills" / "specle").mkdir(parents=True)
    await (root / "skills" / "specle" / "SKILL.md").write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_version: '1.0'\n"
        "specle_group: Reference\ndescription: Reference.\nusage: Use for help.\n---\n"
    )
    await (root / "workflows").mkdir()
    await (root / "workflows" / "control-directory.md").write_text(
        "---\nname: control-directory\ndescription: Resolve shared paths.\n"
        "usage: Use before accessing shared records.\nspecle_managed: true\n"
        "specle_version: '1.0'\n---\n\n# Control directory\n"
    )
    await (root / "workflows" / "custom.md").write_text(
        "# Project workflow\n\nUse the `project-specific` workflow.\n"
    )

    inventory = await scan_managed_inventory(tmp_path)

    assert any(
        item.path == Path("workflows/control-directory.md")
        for item in inventory.resources
    )
    assert Path("workflows/custom.md") in inventory.unmanaged_resources
    assert [skill.metadata.name for skill in inventory.skills] == ["specle"]


@pytest.mark.anyio
async def test_workflow_reference_is_resolved_within_guidance_root(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / "global-guidance")
    skill = root / "skills" / "specle" / "SKILL.md"
    policy = root / "policies" / "workflows.md"
    workflow = root / "workflows" / "control-directory.md"
    await skill.parent.mkdir(parents=True)
    await policy.parent.mkdir(parents=True)
    await workflow.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_version: '1.0'\n"
        "specle_group: Reference\ndescription: Reference.\nusage: Use for help.\n"
        "---\n\nUse the `control-directory` workflow.\n"
    )
    await policy.write_text("---\nspecle_managed: true\nspecle_version: '1.0'\n---\n")
    await workflow.write_text(
        "---\nname: control-directory\ndescription: Resolve shared paths.\n"
        "usage: Use before accessing shared records.\nspecle_managed: true\n"
        "specle_version: '1.0'\n---\n"
    )

    inventory = await scan_managed_inventory(Path(root))
    assert any(
        item.path == Path("workflows/control-directory.md")
        for item in inventory.resources
    )


@pytest.mark.anyio
async def test_unresolved_workflow_reference_reports_expected_location(
    tmp_path: Path,
) -> None:
    skill = anyio.Path(tmp_path) / "skills" / "specle" / "SKILL.md"
    await skill.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_group: Reference\n"
        "description: Reference.\nusage: Use for help.\n---\n\n"
        "Use the `control-directory` workflow.\n"
    )

    with pytest.raises(
        SkillMetadataError, match="control-directory.*workflows/control-directory.md"
    ):
        await scan_managed_inventory(tmp_path)


@pytest.mark.anyio
async def test_invalid_workflow_reference_reports_the_calling_skill(
    tmp_path: Path,
) -> None:
    skill = anyio.Path(tmp_path) / "skills" / "specle" / "SKILL.md"
    await skill.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_group: Reference\n"
        "description: Reference.\nusage: Use for help.\n---\n\n"
        "Use the `Invalid Name` workflow.\n"
    )

    with pytest.raises(SkillMetadataError, match="specle/SKILL.md.*Invalid Name"):
        await scan_managed_inventory(tmp_path)


@pytest.mark.anyio
async def test_packaged_workflow_validation_remains_strict_during_repair(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path)
    skill = root / "skills" / "specle" / "SKILL.md"
    workflow = root / "workflows" / "broken.md"
    await skill.parent.mkdir(parents=True)
    await workflow.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_group: Reference\n"
        "description: Reference.\nusage: Use for help.\n---\n"
    )
    await workflow.write_text("---\nname: [broken\nspecle_managed: true\n---\n")

    with pytest.raises(SkillMetadataError, match="invalid workflow frontmatter"):
        await scan_managed_inventory(tmp_path, packaged=True, repair_workflows=True)


@pytest.mark.anyio
async def test_managed_workflow_references_are_resolved_and_report_missing_targets(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path)
    skill = root / "skills" / "specle" / "SKILL.md"
    policy = root / "policies" / "workflows.md"
    parent = root / "workflows" / "parent.md"
    child = root / "workflows" / "child.md"
    await skill.parent.mkdir(parents=True)
    await policy.parent.mkdir(parents=True)
    await parent.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nname: specle\nspecle_managed: true\nspecle_group: Reference\n"
        "description: Reference.\nusage: Use for help.\n---\n"
    )
    await policy.write_text("---\nspecle_managed: true\nspecle_version: '1.0'\n---\n")
    metadata = (
        "---\nname: {name}\ndescription: Shared procedure.\n"
        "usage: Use for this procedure.\nspecle_managed: true\n---\n"
    )
    await child.write_text(metadata.format(name="child"))
    await parent.write_text(
        metadata.format(name="parent") + "Use the `child` workflow.\n"
    )

    inventory = await scan_managed_inventory(tmp_path)
    assert {resource.path.name for resource in inventory.resources} >= {
        "parent.md",
        "child.md",
    }

    await parent.write_text(
        metadata.format(name="parent") + "Use the `missing` workflow.\n"
    )
    with pytest.raises(
        SkillMetadataError, match="parent.md.*missing.*workflows/missing.md"
    ):
        await scan_managed_inventory(tmp_path)
