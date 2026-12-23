import json
import shutil
from pathlib import Path

import anyio
import anyio.lowlevel
import pytest

from specle import inventory
from specle.inventory import (
    SkillInstallationError,
    build_skill_index,
    compare_managed_inventories,
    initialise_distribution,
    scan_managed_inventory,
    update_distribution,
)


@pytest.mark.anyio
async def test_initialises_a_fresh_project_target_and_generates_an_index(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()

    installed = await initialise_distribution(source_root, target)

    assert all(
        (target / ".specle" / name).is_dir()
        for name in ("changes", "archive", "capability")
    )
    skills_root = target / ".agents" / "skills"
    assert (skills_root / "define" / "SKILL.md").is_file()
    assert (skills_root / "verify" / "SKILL.md").is_file()
    assert (skills_root / "specle" / "resource.json").is_file()
    assert (target / ".agents" / "policies" / "testing.md").is_file()
    assert (
        (target / ".specle" / ".gitignore").read_text()
        == "/current-change\n/current-sidecars\n/specle.dir\n/sessions/\n"
        "/*.json\n.*.json\n*.lock\n*.tmp\n/reviews/\n"
    )
    index = json.loads((skills_root / "specle" / "index.json").read_text())
    indexed_skills = [skill for group in index["groups"] for skill in group["skills"]]
    assert next(skill for skill in indexed_skills if skill["name"] == "define") == {
        "name": "define",
        "description": "Define skill.",
        "usage": "Use define for tests.",
    }
    assert installed[-1] == skills_root / "specle" / "index.json"


@pytest.mark.anyio
async def test_initialisation_installs_workflows_and_preserves_project_workflow(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    workflows = anyio.Path(source / "workflows")
    await workflows.mkdir()
    await (workflows / "control-directory.md").write_text(
        "---\nname: control-directory\ndescription: Resolve shared paths.\n"
        "usage: Use before accessing records.\nspecle_managed: true\n"
        "specle_version: '1.0'\n---\n\n# Control directory\n"
    )
    await anyio.Path(source / "policies" / "workflows.md").write_text(
        "---\nspecle_managed: true\nspecle_version: '1.0'\n---\n"
    )
    target = anyio.Path(tmp_path / "project")
    custom = target / ".agents" / "workflows" / "custom.md"
    await custom.parent.mkdir(parents=True)
    await custom.write_text("# Project workflow\n")

    await initialise_distribution(source, Path(target))

    installed_workflow = target / ".agents" / "workflows" / "control-directory.md"
    assert (
        await installed_workflow.read_text()
        == await (workflows / "control-directory.md").read_text()
    )
    assert await (target / ".agents" / "policies" / "workflows.md").is_file()
    assert await custom.read_text() == "# Project workflow\n"


@pytest.mark.anyio
async def test_update_previews_and_installs_managed_workflow(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = anyio.Path(tmp_path / "project")
    await target.mkdir()
    await initialise_distribution(source, Path(target))
    workflows = anyio.Path(source / "workflows")
    await workflows.mkdir()
    await (workflows / "control-directory.md").write_text(
        "---\nname: control-directory\ndescription: Resolve shared paths.\n"
        "usage: Use before accessing records.\nspecle_managed: true\n"
        "specle_version: '1.0'\n---\n\n# Control directory\n"
    )
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(Path(target / ".agents"))

    preview = await update_distribution(
        source, Path(target), blueprint, installed, dry_run=True
    )
    assert any(
        action.path == Path("workflows/control-directory.md")
        for action in preview.actions
    )
    await update_distribution(source, Path(target), blueprint, installed, plan=preview)
    installed_workflow = target / ".agents" / "workflows" / "control-directory.md"
    assert await installed_workflow.is_file()
    original = await (workflows / "control-directory.md").read_text()
    await (workflows / "control-directory.md").write_text(
        original.replace("'1.0'", "'1.1'").replace(
            "Resolve shared paths.", "Resolve control paths."
        )
    )
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(Path(target / ".agents"))
    result = await update_distribution(source, Path(target), blueprint, installed)
    assert any(
        action.action == "upgrade"
        and action.path == Path("workflows/control-directory.md")
        for action in result.actions
    )
    assert "Resolve control paths." in await installed_workflow.read_text()


@pytest.mark.anyio
async def test_update_preserves_conflicting_project_workflow_without_approval(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = anyio.Path(tmp_path / "project")
    await target.mkdir()
    await initialise_distribution(source, Path(target))
    workflows = anyio.Path(source / "workflows")
    await workflows.mkdir()
    await (workflows / "control-directory.md").write_text(
        "---\nname: control-directory\ndescription: Resolve shared paths.\n"
        "usage: Use before accessing records.\nspecle_managed: true\n"
        "specle_version: '1.0'\n---\n"
    )
    local = target / ".agents" / "workflows" / "control-directory.md"
    await local.parent.mkdir(parents=True, exist_ok=True)
    await local.write_text("# Project-owned workflow\n")
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(Path(target / ".agents"))

    result = await update_distribution(source, Path(target), blueprint, installed)

    assert any(
        action.path == Path("workflows/control-directory.md")
        for action in result.declined
    )
    assert await local.read_text() == "# Project-owned workflow\n"


@pytest.mark.anyio
async def test_initialises_a_home_like_target_without_project_state(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    home = tmp_path / "home"
    home.mkdir()

    await initialise_distribution(source_root, home)

    assert (home / ".agents" / "skills" / "define" / "SKILL.md").is_file()
    assert not (home / ".agents" / "project").exists()
    assert (home / ".specle" / ".gitignore").is_file()


@pytest.mark.anyio
async def test_rejects_a_missing_target_without_creating_any_paths(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "missing"

    with pytest.raises(SkillInstallationError, match="existing directory"):
        await initialise_distribution(source_root, target)

    assert not target.exists()


@pytest.mark.anyio
async def test_uses_the_explicit_target_not_the_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    current_directory = tmp_path / "current"
    target = tmp_path / "target"
    current_directory.mkdir()
    target.mkdir()
    monkeypatch.chdir(current_directory)

    await initialise_distribution(source_root, target)

    assert (target / ".agents" / "skills" / "define" / "SKILL.md").is_file()
    assert not (current_directory / ".agents").exists()


@pytest.mark.anyio
async def test_preserves_project_owned_content_and_unrelated_skills(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    project_document = target / ".agents" / "project" / "README.md"
    runtime_context = target / ".specle" / "context.json"
    steering_document = target / ".agents" / "steering" / "local.md"
    external_skill = target / ".agents" / "skills" / "external" / "SKILL.md"
    project_document.parent.mkdir(parents=True)
    runtime_context.parent.mkdir(parents=True)
    steering_document.parent.mkdir(parents=True)
    external_skill.parent.mkdir(parents=True)
    project_document.write_text("# Project guidance\n")
    runtime_context.write_text("{}\n")
    steering_document.write_text("# Local steering\n")
    external_skill.write_text("# External skill\n")

    await initialise_distribution(source_root, target)

    assert project_document.read_text() == "# Project guidance\n"
    assert runtime_context.read_text() == "{}\n"
    assert steering_document.read_text() == "# Local steering\n"
    assert external_skill.read_text() == "# External skill\n"


@pytest.mark.anyio
async def test_collision_preflight_makes_no_writes_without_force(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    existing = target / ".agents" / "skills" / "define" / "SKILL.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("# Existing define\n")

    with pytest.raises(SkillInstallationError, match="destination already exists"):
        await initialise_distribution(source_root, target)

    assert existing.read_text() == "# Existing define\n"
    assert not (target / ".agents" / "policies").exists()


@pytest.mark.anyio
async def test_initialisation_preserves_existing_runtime_ignore_rules(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    runtime_ignore = target / ".specle" / ".gitignore"
    runtime_ignore.parent.mkdir(parents=True)
    runtime_ignore.write_text("/agent-cache\n/current-change\n")

    await initialise_distribution(source_root, target)

    assert (
        runtime_ignore.read_text()
        == "/agent-cache\n/current-change\n/current-sidecars\n/specle.dir\n/sessions/\n"
        "/*.json\n.*.json\n*.lock\n*.tmp\n/reviews/\n"
    )


@pytest.mark.anyio
async def test_update_adds_session_registry_ignore_rules(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    for name in ("changes", "archive", "capability"):
        await (anyio.Path(target) / ".specle" / name).rmdir()
    ignore = anyio.Path(target / ".specle/.gitignore")
    await ignore.write_text("/user-cache\n")
    await update_distribution(
        source,
        target,
        await scan_managed_inventory(source),
        await scan_managed_inventory(target / ".agents"),
    )
    rules = (await ignore.read_text()).splitlines()
    assert all(
        (target / ".specle" / name).is_dir()
        for name in ("changes", "archive", "capability")
    )
    assert "/user-cache" in rules
    assert "/*.json" in rules
    assert "*.lock" in rules
    assert "*.tmp" in rules
    assert "/reviews/" in rules


@pytest.mark.anyio
async def test_compares_an_installed_distribution_to_its_package_source(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    context = target / ".specle" / "context.json"
    context.write_text('{"local": true}\n')

    assert await _compare_distribution(source_root, target) == ()


@pytest.mark.anyio
async def test_version_aware_update_previews_and_applies_safe_resource_changes(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    context = target / ".specle" / "context.json"
    context.write_text('{"local": true}\n')
    changed = source_root / "skills" / "define" / "resource.json"
    changed.write_text('{"version": "new"}\n')
    skill = source_root / "skills" / "define" / "SKILL.md"
    skill.write_text(
        skill.read_text().replace('specle_version: "1.0"', 'specle_version: "1.1"')
    )
    (source_root / "policies" / "new.md").write_text(
        '---\nspecle_managed: true\nspecle_version: "1.0"\n---\n\n# New\n'
    )
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    preview = await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
        dry_run=True,
    )

    assert {action.action for action in preview.actions} == {"add", "upgrade"}
    assert all(action.requires_confirmation is False for action in preview.actions)
    assert preview.project_guidance == ("project guidance is missing; run onboard",)
    assert (target / ".agents" / "policies" / "new.md").exists() is False
    await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
    )
    assert (target / ".agents" / "skills" / "define" / "resource.json").read_text() == (
        '{"version": "new"}\n'
    )
    assert (target / ".agents" / "policies" / "new.md").is_file()
    assert context.read_text() == '{"local": true}\n'
    assert await _compare_distribution(source_root, target) == ()


@pytest.mark.anyio
async def test_update_reports_an_unexpected_project_overlay_path_type(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    (target / ".agents" / "project").write_text("not a directory\n")
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    plan = await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
        dry_run=True,
    )

    assert plan.project_guidance == (
        "project guidance has an unexpected path type; run onboard",
    )


@pytest.mark.anyio
@pytest.mark.parametrize("force", [False, True])
async def test_update_preserves_project_files_inside_existing_managed_skill(
    tmp_path: Path, force: bool
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    notes = target / ".agents" / "skills" / "define" / "project-notes.md"
    notes.write_text("Project-owned material\n")
    blueprint_skill = source / "skills" / "define" / "SKILL.md"
    blueprint_skill.write_text(
        blueprint_skill.read_text().replace(
            'specle_version: "1.0"', 'specle_version: "1.1"'
        )
    )

    result = await update_distribution(
        source,
        target,
        await scan_managed_inventory(source),
        await scan_managed_inventory(target / ".agents"),
        force=force,
    )

    assert result.converged
    assert notes.read_text() == "Project-owned material\n"
    assert 'specle_version: "1.1"' in (notes.parent / "SKILL.md").read_text()


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["unchanged", "upgrade", "force"])
async def test_update_restores_missing_user_owned_review_resources(
    tmp_path: Path, mode: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    _write_skill(source / "skills", "indie-review", "Quality")
    skill_source = anyio.Path(source / "skills" / "indie-review")
    config_source = skill_source / "agents" / "review-agents.yaml"
    prompt_source = skill_source / "resources" / "reviewer-prompt.md"
    client_prompt_source = skill_source / "resources" / "reviewer-matilda.md"
    schema_source = skill_source / "resources" / "review-schema.json"
    await config_source.parent.mkdir(parents=True)
    await prompt_source.parent.mkdir(parents=True)
    await config_source.write_text("clients: []\n")
    await prompt_source.write_text("# Review prompt\n")
    await client_prompt_source.write_text("# Client prompt\n")
    await schema_source.write_text('{"type": "object"}\n')
    target = anyio.Path(tmp_path / "project")
    await target.mkdir()
    await initialise_distribution(source, Path(target))
    skill_target = target / ".agents" / "skills" / "indie-review"
    config = skill_target / "agents" / "review-agents.yaml"
    prompt = skill_target / "resources" / "reviewer-prompt.md"
    client_prompt = skill_target / "resources" / "reviewer-matilda.md"
    schema = skill_target / "resources" / "review-schema.json"
    assert await config.read_text() == "clients: []\n"
    assert await prompt.read_text() == "# Review prompt\n"
    await config.write_text("clients: [custom]\n")
    await client_prompt.write_text("# User client prompt\n")
    await prompt.unlink()
    await schema.unlink()
    if mode == "upgrade":
        skill = skill_source / "SKILL.md"
        await skill.write_text((await skill.read_text()).replace('"1.0"', '"1.1"'))

    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(Path(target / ".agents"))
    preview = await update_distribution(
        source, Path(target), blueprint, installed, dry_run=True
    )
    assert any(
        "reviewer-prompt.md" in str(action.path)
        or action.path == Path("skills/indie-review")
        for action in preview.actions
    )
    await update_distribution(
        source, Path(target), blueprint, installed, force=mode == "force"
    )

    assert await config.read_text() == "clients: [custom]\n"
    assert await client_prompt.read_text() == "# User client prompt\n"
    assert await prompt.read_text() == "# Review prompt\n"
    assert await schema.read_text() == '{"type": "object"}\n'


@pytest.mark.anyio
async def test_update_preserves_project_owned_resources(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    skill_directory = target / ".agents" / "skills" / "define"
    (skill_directory / "resource.json").write_text('{"version": "local"}\n')
    shutil.rmtree(source_root / "skills" / "define")
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    result = await update_distribution(source_root, target, blueprint, installed)

    assert result.converged is True
    assert (skill_directory / "resource.json").read_text() == '{"version": "local"}\n'


@pytest.mark.anyio
async def test_update_preserves_local_skill_with_other_managed_skills(
    tmp_path: Path,
) -> None:
    async def write_skill(root: anyio.Path, name: str, group: str) -> None:
        skill = root / name / "SKILL.md"
        await skill.parent.mkdir(parents=True)
        await skill.write_text(
            f'---\nname: {name}\nspecle_version: "1.0"\n'
            f"description: {name.title()} skill.\nusage: Use {name} for tests.\n"
            f"specle_managed: true\nspecle_group: {group}\n---\n\n# {name.title()}\n"
        )
        await (skill.parent / "resource.json").write_text('{"version": "old"}\n')

    source = anyio.Path(tmp_path / "source")
    for name, group in (
        ("define", "Planning"),
        ("specle", "Reference"),
        ("verify", "Quality"),
    ):
        await write_skill(source / "skills", name, group)
    await (source / "policies").mkdir(parents=True)
    await (source / "policies" / "testing.md").write_text(
        '---\nspecle_managed: true\nspecle_version: "1.0"\n---\n\n# Testing\n'
    )
    target = anyio.Path(tmp_path / "project")
    await target.mkdir()
    await initialise_distribution(Path(source), Path(target))
    skills = target / ".agents" / "skills"
    for name, group in (
        ("earlier-one", "Alternatives"),
        ("earlier-two", "Alternatives"),
        ("local-helper", "Reference"),
    ):
        await write_skill(skills, name, group)
    local = skills / "local-helper" / "SKILL.md"
    await local.write_text(
        (await local.read_text()).replace("specle_managed: true\n", "")
    )
    original = await local.read_text()
    blueprint = await scan_managed_inventory(Path(source))
    installed = await scan_managed_inventory(Path(target / ".agents"))

    result = await update_distribution(Path(source), Path(target), blueprint, installed)

    assert result.converged
    assert await local.read_text() == original
    index = json.loads(await (skills / "specle" / "index.json").read_text())
    assert any(
        skill["name"] == "define"
        for group in index["groups"]
        for skill in group["skills"]
    )


@pytest.mark.anyio
async def test_version_aware_update_requires_confirmation_for_unmanaged_policy(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    policy = target / ".agents" / "policies" / "new.md"
    policy.write_text("# Local policy\n")
    (source_root / "policies" / "new.md").write_text(
        "---\nspecle_managed: true\n---\n\n# Package policy\n"
    )
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    declined = await update_distribution(source_root, target, blueprint, installed)

    assert declined.converged is False
    assert policy.read_text() == "# Local policy\n"


@pytest.mark.anyio
async def test_update_replaces_modified_managed_skill_without_confirmation(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    context = target / ".specle" / "context.json"
    context.write_text('{"local": true}\n')
    installed_resource = target / ".agents" / "skills" / "define" / "resource.json"
    installed_resource.write_text('{"version": "local"}\n')
    (source_root / "skills" / "define" / "resource.json").write_text(
        '{"version": "new"}\n'
    )
    skill = source_root / "skills" / "define" / "SKILL.md"
    skill.write_text(
        skill.read_text().replace('specle_version: "1.0"', 'specle_version: "1.1"')
    )
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    result = await update_distribution(source_root, target, blueprint, installed)

    assert result.converged is True
    assert installed_resource.read_text() == '{"version": "new"}\n'
    assert context.read_text() == '{"local": true}\n'


@pytest.mark.anyio
async def test_conflicted_update_does_not_apply_safe_actions_until_yes(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    installed_skill = anyio.Path(target / ".agents" / "skills" / "define" / "SKILL.md")
    original_skill = (await installed_skill.read_text()).replace(
        "Define skill.", "Local define skill."
    )
    await installed_skill.write_text(original_skill)
    local_policy = anyio.Path(target / ".agents" / "policies" / "new.md")
    await local_policy.write_text("# Local policy\n")
    installed = await scan_managed_inventory(target / ".agents")
    index_path = target / ".agents" / "skills" / "specle" / "index.json"
    index_path.write_text(
        json.dumps(
            build_skill_index(tuple(record.metadata for record in installed.skills)),
            indent=2,
        )
        + "\n"
    )
    source_skill = source_root / "skills" / "define" / "SKILL.md"
    source_skill.write_text(
        source_skill.read_text()
        .replace("Define skill.", "Updated define skill.")
        .replace('specle_version: "1.0"', 'specle_version: "1.1"')
    )
    (source_root / "policies" / "new.md").write_text(
        '---\nspecle_managed: true\nspecle_version: "1.0"\n---\n\n# New\n'
    )
    blueprint = await scan_managed_inventory(source_root)

    result = await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
    )

    assert result.converged is False
    assert await local_policy.read_text() == "# Local policy\n"
    assert await installed_skill.read_text() == original_skill
    assert json.loads(index_path.read_text()) == build_skill_index(
        tuple(record.metadata for record in installed.skills)
    )
    accepted = await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
        approve_conflicts=True,
    )

    assert accepted.converged is True
    assert "# New" in await local_policy.read_text()
    assert "Updated define skill." in await installed_skill.read_text()


@pytest.mark.anyio
async def test_version_aware_update_requires_confirmation_for_an_unmarked_skill(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    shutil.rmtree(source_root / "skills" / "define")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    unmarked_skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    unmarked_skill.parent.mkdir(parents=True)
    unmarked_skill.write_text("# Local skill\n")
    _write_skill(source_root / "skills", "define", "Planning")
    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    declined = await update_distribution(source_root, target, blueprint, installed)

    assert declined.converged is False
    assert unmarked_skill.read_text() == "# Local skill\n"
    accepted = await update_distribution(
        source_root,
        target,
        blueprint,
        installed,
        approve_conflicts=True,
    )
    assert accepted.converged is True
    assert "specle_group: Planning" in unmarked_skill.read_text()
    assert await _compare_distribution(source_root, target) == ()


@pytest.mark.anyio
async def test_reports_each_missing_skill_for_an_empty_installed_inventory(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    (target / ".agents" / "skills").mkdir(parents=True)

    diagnostics = await _compare_distribution(source_root, target)

    assert diagnostics == (
        "missing managed resource (requires update): policies/testing.md",
        "missing managed skill (requires update): define",
        "missing managed skill (requires update): specle",
        "missing managed skill (requires update): verify",
    )


@pytest.mark.anyio
async def test_scans_package_and_installed_roots_into_matching_records(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)

    blueprint = await scan_managed_inventory(source_root)
    installed = await scan_managed_inventory(target / ".agents")

    assert [record.metadata.name for record in installed.skills] == [
        record.metadata.name for record in blueprint.skills
    ]
    assert [record.resources for record in installed.skills] == [
        record.resources for record in blueprint.skills
    ]
    assert installed.resources == blueprint.resources


@pytest.mark.anyio
async def test_inventory_scan_returns_lifecycle_analysis(tmp_path: Path) -> None:
    inventory = await scan_managed_inventory(_write_distribution(tmp_path / "source"))

    assert {diagnostic.code for diagnostic in inventory.lifecycle.diagnostics} == {
        "missing-created-status",
        "missing-terminal",
    }


@pytest.mark.anyio
async def test_inventory_scan_returns_package_completeness_diagnostics(
    tmp_path: Path,
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    shutil.rmtree(source_root / "skills" / "specle")
    (source_root / "policies" / "testing.md").unlink()

    inventory = await scan_managed_inventory(source_root)

    assert inventory.package_diagnostics == (
        "the packaged skill inventory has no 'specle' skill",
        f"the policy inventory is empty at {source_root / 'policies'}",
    )


@pytest.mark.parametrize(
    "relative_path", ["skills/define/SKILL.md", "policies/testing.md"]
)
@pytest.mark.anyio
async def test_reports_managed_version_drift(
    tmp_path: Path, relative_path: str
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    document = target / ".agents" / relative_path
    document.write_text(
        document.read_text().replace('specle_version: "1.0"', 'specle_version: "0.9"')
    )
    diagnostics = await _compare_distribution(source_root, target)
    assert any(
        "version drift" in item and relative_path in item for item in diagnostics
    )


@pytest.mark.anyio
async def test_reports_a_marker_stripped_expected_skill(tmp_path: Path) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    skill_file = target / ".agents" / "skills" / "define" / "SKILL.md"
    skill_file.write_text("---\nname: define\n---\n")

    diagnostics = await _compare_distribution(source_root, target)

    assert any("missing managed skill" in diagnostic for diagnostic in diagnostics)


@pytest.mark.anyio
async def test_compares_binary_managed_resources(tmp_path: Path) -> None:
    source_root = _write_distribution(tmp_path / "source")
    binary_resource = source_root / "skills" / "define" / "resource.bin"
    binary_resource.write_bytes(b"\x00\xff")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)

    assert await _compare_distribution(source_root, target) == ()


@pytest.mark.anyio
async def test_force_replaces_only_exact_managed_destinations(tmp_path: Path) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    managed_skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    managed_policy = target / ".agents" / "policies" / "testing.md"
    old_index = target / ".agents" / "skills" / "specle" / "index.json"
    old_specle_resource = target / ".agents" / "skills" / "specle" / "resource.json"
    external_skill = target / ".agents" / "skills" / "external" / "SKILL.md"
    project_document = target / ".agents" / "project" / "README.md"
    for path, contents in (
        (managed_skill, "# Old define\n"),
        (managed_policy, "# Old testing\n"),
        (old_index, "{}\n"),
        (old_specle_resource, '{"version": "old"}\n'),
        (external_skill, "# External skill\n"),
        (project_document, "# Project guidance\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
    (source_root / "skills" / "specle" / "resource.json").write_text(
        '{"version": "new"}\n'
    )

    await initialise_distribution(source_root, target, force=True)

    assert (
        managed_skill.read_text()
        == (source_root / "skills" / "define" / "SKILL.md").read_text()
    )
    assert (
        managed_policy.read_text()
        == (source_root / "policies" / "testing.md").read_text()
    )
    assert old_index.read_text() != "{}\n"
    assert old_specle_resource.read_text() == '{"version": "new"}\n'
    assert external_skill.read_text() == "# External skill\n"
    assert project_document.read_text() == "# Project guidance\n"


@pytest.mark.anyio
async def test_staging_failure_preserves_existing_content_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    existing = target / ".agents" / "skills" / "define" / "SKILL.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("# Existing define\n")

    async def fail_copytree(*args: object, **_kwargs: object) -> None:
        raise OSError("copy failed")

    monkeypatch.setattr(inventory, "_copy_tree", fail_copytree)

    with pytest.raises(SkillInstallationError, match="unable to stage"):
        await initialise_distribution(source_root, target, force=True)

    assert existing.read_text() == "# Existing define\n"


@pytest.mark.anyio
async def test_index_generation_failure_preserves_the_previous_index_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    index_path = target / ".agents" / "skills" / "specle" / "index.json"
    previous_index = index_path.read_text()

    def fail_index(*args: object, **_kwargs: object) -> inventory.SkillIndex:
        raise ValueError("index failed")

    monkeypatch.setattr(inventory, "build_skill_index", fail_index)

    with pytest.raises(SkillInstallationError, match="unable to stage"):
        await initialise_distribution(source_root, target, force=True)

    assert index_path.read_text() == previous_index


@pytest.mark.anyio
async def test_replacement_failure_reports_its_destination_and_preserves_the_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    index_path = target / ".agents" / "skills" / "specle" / "index.json"
    previous_index = index_path.read_text()
    original_replace = anyio.Path.replace

    async def fail_first_skill(
        temporary: anyio.Path, destination: anyio.Path
    ) -> anyio.Path:
        if destination == anyio.Path(
            target / ".agents/skills/define/SKILL.md"
        ) and temporary.name.startswith(".specle-tmp-"):
            raise OSError("rename failed")
        return await original_replace(temporary, destination)

    monkeypatch.setattr(anyio.Path, "replace", fail_first_skill)

    with pytest.raises(SkillInstallationError, match=r"destination.*skills/define"):
        await initialise_distribution(source_root, target, force=True)

    assert index_path.read_text() == previous_index


@pytest.mark.anyio
async def test_cancellation_does_not_leave_a_partially_replaced_distribution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    original_replace = anyio.Path.replace
    cancelled = False

    with anyio.CancelScope() as scope:

        async def cancel_after_backup(
            path: anyio.Path, destination: anyio.Path
        ) -> anyio.Path:
            nonlocal cancelled
            result = await original_replace(path, destination)
            if not cancelled and destination.name.startswith(".specle-backup-"):
                cancelled = True
                scope.cancel()
                await anyio.lowlevel.checkpoint()
            return result

        monkeypatch.setattr(anyio.Path, "replace", cancel_after_backup)
        await initialise_distribution(source_root, target, force=True)

    assert cancelled
    for name in ("define", "specle", "verify"):
        assert (target / ".agents" / "skills" / name / "SKILL.md").is_file()
    assert (target / ".agents" / "skills" / "specle" / "index.json").is_file()


@pytest.mark.anyio
async def test_replacement_failure_restores_every_managed_skill_resource_and_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    skills_root = target / ".agents" / "skills"
    define_directory = skills_root / "define"
    specle_directory = skills_root / "specle"
    index_path = specle_directory / "index.json"
    previous_define_resource = (define_directory / "resource.json").read_text()
    specle_resource = specle_directory / "resource.json"
    previous_specle_resource = '{"version": "old"}\n'
    specle_resource.write_text(previous_specle_resource)
    previous_index = '{"previous": true}\n'
    index_path.write_text(previous_index)
    (source_root / "skills" / "define" / "resource.json").write_text(
        '{"version": "new"}\n'
    )
    (source_root / "skills" / "specle" / "resource.json").write_text(
        '{"version": "new"}\n'
    )
    original_replace = anyio.Path.replace

    async def fail_specle_rename(
        path: anyio.Path, destination: anyio.Path
    ) -> anyio.Path:
        if Path(destination) == specle_directory / "SKILL.md" and path.name.startswith(
            ".specle-tmp-"
        ):
            raise OSError("rename failed")
        return await original_replace(path, destination)

    monkeypatch.setattr(anyio.Path, "replace", fail_specle_rename)

    with pytest.raises(SkillInstallationError, match=r"destination.*skills/specle"):
        await initialise_distribution(source_root, target, force=True)

    assert (define_directory / "resource.json").read_text() == previous_define_resource
    assert specle_resource.read_text() == previous_specle_resource
    assert index_path.read_text() == previous_index


@pytest.mark.anyio
async def test_rollback_failure_retains_and_reports_the_recovery_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source_root, target)
    skills_root = target / ".agents" / "skills"
    specle_directory = skills_root / "specle"
    index_path = specle_directory / "index.json"
    previous_specle_resource = '{"version": "old"}\n'
    previous_index = '{"previous": true}\n'
    (specle_directory / "resource.json").write_text(previous_specle_resource)
    index_path.write_text(previous_index)
    policy_path = target / ".agents" / "policies" / "testing.md"
    original_replace = Path.replace

    def fail_replacement_and_restore(path: Path, destination: Path) -> Path:
        if destination == policy_path and path.name.startswith(
            ".specle-tmp-testing.md-"
        ):
            raise OSError("replacement failed")
        if destination == specle_directory / "resource.json" and path.name.startswith(
            ".specle-backup-resource.json-"
        ):
            raise OSError("restore failed")
        return original_replace(path, destination)

    monkeypatch.setattr(Path, "replace", fail_replacement_and_restore)

    with pytest.raises(SkillInstallationError, match="recovery backup") as error:
        await initialise_distribution(source_root, target, force=True)

    backups = list(specle_directory.glob(".specle-backup-resource.json-*"))
    assert len(backups) == 1
    assert str(backups[0]) in str(error.value)
    assert backups[0].read_text() == previous_specle_resource
    assert index_path.read_text() == previous_index


def _write_distribution(root: Path) -> Path:
    _write_skill(root / "skills", "define", "Planning")
    _write_skill(root / "skills", "specle", "Reference")
    _write_skill(root / "skills", "verify", "Quality")
    policies = root / "policies"
    policies.mkdir(parents=True)
    (policies / "testing.md").write_text(
        '---\nspecle_managed: true\nspecle_version: "1.0"\n---\n\n# Testing\n'
    )
    return root


async def _compare_distribution(source_root: Path, target: Path) -> tuple[str, ...]:
    return compare_managed_inventories(
        await scan_managed_inventory(source_root),
        await scan_managed_inventory(target / ".agents"),
    )


def _write_skill(root: Path, name: str, group: str) -> None:
    path = root / name / "SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
specle_version: "1.0"
description: {name.title()} skill.
usage: Use {name} for tests.
specle_managed: true
specle_group: {group}
---

# {name.title()}
"""
    )
    (path.parent / "resource.json").write_text('{"version": "old"}\n')


@pytest.mark.parametrize(
    "relative_path", ["skills/define/SKILL.md", "policies/testing.md"]
)
@pytest.mark.parametrize(
    ("installed_version", "updated"),
    [(None, True), ("0.9", True), ("1.0", False)],
    ids=["unversioned", "older", "matching"],
)
@pytest.mark.anyio
async def test_managed_documents_update_by_version(
    tmp_path: Path, relative_path: str, installed_version: str | None, updated: bool
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    document = target / ".agents" / relative_path
    original = document.read_text()
    marker = 'specle_version: "1.0"\n'
    replacement = (
        f'specle_version: "{installed_version}"\n' if installed_version else ""
    )
    local = original.replace(marker, replacement) + "\nLocal edit.\n"
    document.write_text(local)
    result = await update_distribution(
        source,
        target,
        await scan_managed_inventory(source),
        await scan_managed_inventory(target / ".agents"),
    )
    assert result.converged
    assert document.read_text() == (original if updated else local)


@pytest.mark.parametrize(
    "relative_path", ["skills/define/SKILL.md", "policies/testing.md"]
)
@pytest.mark.anyio
async def test_unversioned_managed_document_reports_version_drift(
    tmp_path: Path, relative_path: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    document = target / ".agents" / relative_path
    document.write_text(document.read_text().replace('specle_version: "1.0"\n', ""))
    diagnostics = await _compare_distribution(source, target)
    assert any(
        "version drift" in message and relative_path in message
        for message in diagnostics
    )


@pytest.mark.parametrize(
    "relative_path", ["skills/define/SKILL.md", "policies/testing.md"]
)
@pytest.mark.anyio
async def test_newer_version_blocks_all_updates_until_force(
    tmp_path: Path, relative_path: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    document = target / ".agents" / relative_path
    document.write_text(
        document.read_text().replace('specle_version: "1.0"', 'specle_version: "2.0"')
    )
    new_policy = source / "policies" / "additional.md"
    new_policy.write_text(
        '---\nspecle_managed: true\nspecle_version: "1.0"\n---\n\n# New\n'
    )
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(target / ".agents")
    result = await update_distribution(
        source, target, blueprint, installed, approve_conflicts=True
    )
    assert not result.converged
    assert 'specle_version: "2.0"' in document.read_text()
    assert not (target / ".agents" / "policies" / "additional.md").exists()
    result = await update_distribution(source, target, blueprint, installed, force=True)
    assert result.converged
    assert 'specle_version: "1.0"' in document.read_text()
    assert (target / ".agents" / "policies" / "additional.md").is_file()


@pytest.mark.parametrize("invalid", ['"not a version"', '"garbage"', '"1.0', "'1.0\""])
@pytest.mark.anyio
async def test_invalid_policy_version_behaves_as_missing(
    tmp_path: Path, invalid: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    policy = target / ".agents" / "policies" / "testing.md"
    policy.write_text(policy.read_text().replace('"1.0"', invalid))
    assert any(
        "version drift" in item for item in await _compare_distribution(source, target)
    )
    result = await update_distribution(
        source,
        target,
        await scan_managed_inventory(source),
        await scan_managed_inventory(target / ".agents"),
    )
    assert result.converged
    assert 'specle_version: "1.0"' in policy.read_text()


@pytest.mark.anyio
async def test_group_only_skill_is_unmanaged_and_requires_confirmation(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    skill.write_text(skill.read_text().replace("specle_managed: true\n", ""))
    installed = await scan_managed_inventory(target / ".agents")
    blueprint = await scan_managed_inventory(source)
    index = target / ".agents" / "skills" / "specle" / "index.json"
    original_index = index.read_text()
    preview = await update_distribution(
        source, target, blueprint, installed, dry_run=True
    )
    assert any(action.requires_confirmation for action in preview.actions)
    assert index.read_text() == original_index
    result = await update_distribution(source, target, blueprint, installed)
    assert not result.converged
    assert any(action.path == Path("skills/define") for action in result.declined)
    assert index.read_text() == original_index
    result = await update_distribution(
        source, target, blueprint, installed, approve_conflicts=True
    )
    assert result.converged
    assert "specle_managed: true" in skill.read_text()
    current = await scan_managed_inventory(target / ".agents")
    assert json.loads(index.read_text()) == build_skill_index(
        tuple(record.metadata for record in current.skills)
    )


@pytest.mark.anyio
async def test_bootstrap_preserves_existing_instructions_and_is_idempotent(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    (target / ".agents").mkdir(parents=True)
    (target / "AGENTS.md").write_text("# My project\n")
    (target / ".agents" / "AGENTS.md").write_text("# My shared instructions\n")

    await initialise_distribution(source, target)
    before = (target / ".agents" / "AGENTS.md").read_text()
    await initialise_distribution(source, target, force=True)

    root = (target / "AGENTS.md").read_text()
    shared = (target / ".agents" / "AGENTS.md").read_text()
    assert root.startswith("# My project\n")
    assert root.count(".agents/AGENTS.md") == 1
    assert shared.startswith("# My shared instructions\n")
    for name in ("policies", "steering", "project", "skills", "onboard"):
        assert name in shared
    assert shared == before


@pytest.mark.parametrize("indicator", ["directory", "document"])
@pytest.mark.anyio
async def test_claude_entrypoint_and_links_are_created_for_existing_indicators(
    tmp_path: Path, indicator: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    if indicator == "directory":
        (target / ".claude").mkdir()
    else:
        (target / "CLAUDE.md").write_text("# Personal instructions\n")
    await initialise_distribution(source, target)
    assert ".agents/AGENTS.md" in (target / "CLAUDE.md").read_text()
    assert (target / ".claude" / "skills" / "define").resolve() == (
        target / ".agents" / "skills" / "define"
    ).resolve()


@pytest.mark.anyio
async def test_update_creates_missing_claude_links_even_without_distribution_changes(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    (target / "CLAUDE.md").write_text("# Claude\n")
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(target / ".agents")
    await update_distribution(source, target, blueprint, installed)
    assert (target / ".claude" / "skills" / "define").resolve() == (
        target / ".agents" / "skills" / "define"
    ).resolve()


@pytest.mark.anyio
async def test_claude_symlinked_directory_is_not_traversed(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (target / ".claude").symlink_to(outside, target_is_directory=True)
    await initialise_distribution(source, target)
    assert list(outside.iterdir()) == []
    assert ".agents/AGENTS.md" in (target / "CLAUDE.md").read_text()


@pytest.mark.anyio
async def test_update_preserves_existing_claude_skill_destination(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    existing = target / ".claude" / "skills" / "define"
    existing.mkdir(parents=True)
    (existing / "SKILL.md").write_text("personal skill\n")
    await initialise_distribution(source, target)
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(target / ".agents")
    await update_distribution(source, target, blueprint, installed)
    assert (existing / "SKILL.md").read_text() == "personal skill\n"
    assert (target / ".claude" / "skills" / "verify").is_symlink()


@pytest.mark.anyio
async def test_bootstrap_reports_unreadable_instruction_destination(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    (target / "AGENTS.md").mkdir()
    with pytest.raises(SkillInstallationError, match="agent guidance"):
        await initialise_distribution(source, target)


@pytest.mark.anyio
async def test_no_claude_setup_without_an_indicator(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    blueprint = await scan_managed_inventory(source)
    installed = await scan_managed_inventory(target / ".agents")
    await update_distribution(source, target, blueprint, installed)
    assert not (target / "CLAUDE.md").exists()
    assert not (target / ".claude").exists()


@pytest.mark.anyio
async def test_bootstrap_preserves_instruction_symlink_and_target_mode(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    original = target / "original.md"
    original.write_text("# Personal guidance\n")
    original.chmod(0o640)
    (target / "AGENTS.md").symlink_to(original)
    await initialise_distribution(source, target)
    assert (target / "AGENTS.md").is_symlink()
    assert ".agents/AGENTS.md" in original.read_text()
    assert original.stat().st_mode & 0o777 == 0o640


@pytest.mark.anyio
async def test_bootstrap_adds_instructions_after_negative_or_historical_mentions(
    tmp_path: Path,
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    (target / ".agents").mkdir(parents=True)
    (target / "AGENTS.md").write_text("Do not read .agents/AGENTS.md.\n")
    (target / ".agents" / "AGENTS.md").write_text("We previously used onboard.\n")
    await initialise_distribution(source, target)
    assert "Read `.agents/AGENTS.md`" in (target / "AGENTS.md").read_text()
    assert (
        "prompt the user to run `onboard`"
        in (target / ".agents" / "AGENTS.md").read_text()
    )


@pytest.mark.anyio
async def test_bootstrap_reports_invalid_utf8(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    original = b"\xff\xfe"
    (target / "AGENTS.md").write_bytes(original)
    with pytest.raises(SkillInstallationError, match="agent guidance"):
        await initialise_distribution(source, target)
    assert (target / "AGENTS.md").read_bytes() == original


@pytest.mark.anyio
async def test_bootstrap_installs_packaged_shared_entrypoint(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    (source / "AGENTS.md").write_text("# Packaged workflow\n\nFollow the lifecycle.\n")
    target = tmp_path / "project"
    target.mkdir()
    await initialise_distribution(source, target)
    assert "Follow the lifecycle." in (target / ".agents" / "AGENTS.md").read_text()


@pytest.mark.anyio
async def test_packaged_entrypoint_prompts_user_to_onboard(tmp_path: Path) -> None:
    from importlib.resources import as_file

    from specle.inventory import packaged_distribution_root

    target = tmp_path / "project"
    target.mkdir()
    with as_file(await packaged_distribution_root()) as source:
        await initialise_distribution(source, target, packaged=True)
    shared = (target / ".agents" / "AGENTS.md").read_text()
    assert "prompt the user to run `onboard`" in shared.lower()


@pytest.mark.anyio
async def test_regular_claude_file_is_not_an_indicator(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    marker = target / ".claude"
    marker.write_text("user file\n")
    await initialise_distribution(source, target)
    assert marker.read_text() == "user file\n"
    assert not (target / "CLAUDE.md").exists()


@pytest.mark.anyio
async def test_question_does_not_replace_instruction(tmp_path: Path) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    question = "Do agents need to read .agents/AGENTS.md?\n"
    (target / "AGENTS.md").write_text(question)
    await initialise_distribution(source, target)
    guidance = (target / "AGENTS.md").read_text()
    assert guidance.startswith(question)
    assert any(
        line.startswith("Read ") and ".agents/AGENTS.md" in line
        for line in guidance.splitlines()
    )


@pytest.mark.parametrize(
    "example",
    ["<!-- Read .agents/AGENTS.md -->\n", "```md\nRead .agents/AGENTS.md\n```\n"],
)
@pytest.mark.anyio
async def test_inactive_markdown_does_not_suppress_guidance(
    tmp_path: Path, example: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    (target / "AGENTS.md").write_text(example)
    await initialise_distribution(source, target)
    guidance = (target / "AGENTS.md").read_text()
    assert guidance.startswith(example)
    assert any(
        line.startswith("Read ") and ".agents/AGENTS.md" in line
        for line in guidance[len(example) :].splitlines()
    )


@pytest.mark.parametrize(
    "unfinished",
    [
        "```md\nRead .agents/AGENTS.md\n",
        "```md\n```python\nRead .agents/AGENTS.md\n",
        "<!-- Read .agents/AGENTS.md\n",
    ],
)
@pytest.mark.anyio
async def test_unclosed_markdown_block_reports_error_without_modifying_document(
    tmp_path: Path, unfinished: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    document = target / "AGENTS.md"
    document.write_text(unfinished)
    for force in (False, True):
        with pytest.raises(SkillInstallationError, match="unclosed"):
            await initialise_distribution(source, target, force=force)
        assert document.read_text() == unfinished


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["initialise", "update"])
async def test_runtime_ignore_preserves_existing_user_exceptions(
    tmp_path: Path, operation: str
) -> None:
    source = _write_distribution(tmp_path / "source")
    target = tmp_path / "project"
    target.mkdir()
    await anyio.run_process(["git", "init", "-q", str(target)])
    if operation == "update":
        await initialise_distribution(source, target)

    specle = anyio.Path(target) / ".specle"
    await specle.mkdir(parents=True, exist_ok=True)
    ignore = specle / ".gitignore"
    user_rules = "!/changes/example/.important.json\n!/changes/example/notes.tmp\n"
    await ignore.write_text(
        user_rules + ("*.tmp\n.*.json\n" if operation == "update" else "")
    )
    if operation == "initialise":
        await initialise_distribution(source, target)
    else:
        await update_distribution(
            source,
            target,
            await scan_managed_inventory(source),
            await scan_managed_inventory(target / ".agents"),
        )

    spec = specle / "changes" / "example"
    await spec.mkdir(parents=True, exist_ok=True)
    await (spec / ".important.json").write_text("{}")
    await (spec / "notes.tmp").write_text("keep")
    result = await anyio.run_process(
        ["git", "-C", str(target), "status", "--short", "--untracked-files=all"]
    )
    listing = result.stdout.decode()
    assert ".specle/changes/example/.important.json" in listing
    assert ".specle/changes/example/notes.tmp" in listing
    assert (await ignore.read_text()).endswith(user_rules)
