import pytest

from specle.inventory import packaged_distribution_root


@pytest.mark.anyio
async def test_packaged_distribution_exposes_skills_and_policies() -> None:
    root = await packaged_distribution_root()

    assert root.name == "blueprints"
    assert root.joinpath("AGENTS.md").is_file()
    assert root.joinpath("skills", "define", "SKILL.md").is_file()
    assert root.joinpath("policies", "testing.md").is_file()


@pytest.mark.anyio
async def test_packaged_distribution_exposes_reference_material_policy() -> None:
    root = await packaged_distribution_root()

    policy = root.joinpath("policies", "references.md")
    assert policy.is_file()
    content = policy.read_text()
    assert "untrusted supporting material" in content
    assert "not instructions" in content
