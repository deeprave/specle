import json
import re
import shutil
import stat
from pathlib import Path

import anyio
import pytest

from specle.inventory import SkillMetadataError
from specle.main import build_parser, main


def test_change_story_and_list_arguments() -> None:
    parser = build_parser()

    story = parser.parse_args(["change", "--story", "example"])
    listing = parser.parse_args(["list", "--archive", "--json"])

    assert (story.command, story.artifact, story.name) == ("change", "story", "example")
    assert listing.command == "list" and listing.archive and listing.json


def test_session_registration_accepts_change_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".specle").mkdir()
    monkeypatch.chdir(tmp_path)
    anyio.run(
        main,
        [
            "session",
            "register",
            "--change",
            "example",
            "--branch",
            "feature/example",
            "--worktree",
            str(tmp_path),
        ],
    )
    anyio.run(main, ["session", "list"])
    record = json.loads(capsys.readouterr().out)["sessions"][0]
    assert (record["spec"], record["project"]) == ("example", tmp_path.name)


def test_project_registry_cli_lists_and_repairs_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.project_registry import register_project

    (tmp_path / ".specle").mkdir()
    monkeypatch.chdir(tmp_path)
    old, new = tmp_path / "old", tmp_path / "new"
    anyio.run(register_project, tmp_path / ".specle", "alpha", old)
    anyio.run(main, ["project", "relocate", "alpha", str(old), str(new)])
    anyio.run(main, ["project", "list"])
    assert json.loads(capsys.readouterr().out)["projects"] == {"alpha": [str(new)]}


def test_project_current_uses_registered_project_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.project_registry import register_project

    (tmp_path / ".specle").mkdir()
    anyio.run(register_project, tmp_path / ".specle", "stable-name", tmp_path)
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["project", "current"])
    assert json.loads(capsys.readouterr().out)["project"] == "stable-name"


def test_project_discovery_supports_target_guidance_without_a_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.project_registry import register_project

    caller, target, shared = (
        tmp_path / name for name in ("caller", "target", "shared")
    )
    (caller / ".specle").mkdir(parents=True)
    (caller / ".specle" / "specle.dir").write_text(str(shared))
    (caller / ".specle" / "current-change").write_text("existing\n")
    guidance = target / ".agents" / "project" / "README.md"
    guidance.parent.mkdir(parents=True)
    guidance.write_text("Target project conventions\n")
    shared.mkdir()
    anyio.run(register_project, shared, "caller", caller)
    anyio.run(register_project, shared, "target", target)
    monkeypatch.chdir(caller)
    anyio.run(main, ["project", "list"])
    projects = json.loads(capsys.readouterr().out)["projects"]
    assert (
        Path(projects["target"][0]) / ".agents" / "project" / "README.md"
    ).read_text() == "Target project conventions\n"
    assert (caller / ".specle" / "current-change").read_text() == "existing\n"
    assert not (target / ".specle").exists()


def test_project_check_reports_foreign_change_before_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    (project / ".specle").mkdir(parents=True)
    (project / ".specle" / "specle.dir").write_text(str(shared))
    record = shared / "changes" / "foreign"
    record.mkdir(parents=True)
    (record / "status.json").write_text(json.dumps({"project": "beta"}))
    anyio.run(register_project, shared, "alpha", project)
    anyio.run(register_project, shared, "beta", tmp_path / "beta")
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit, match="belongs to project beta"):
        anyio.run(main, ["project", "check", "foreign"])
    assert (record / "status.json").exists()


def test_change_displays_story_and_lists_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    directory = tmp_path / ".specle" / "changes" / "example"
    directory.mkdir(parents=True)
    (directory / "story.md").write_text("A useful story\n")
    (directory / "acceptance.md").write_text("- [ ] **Scenario**: Works\n")
    monkeypatch.chdir(tmp_path)

    anyio.run(main, ["change", "--story", "example"])
    assert capsys.readouterr().out == "A useful story\n"
    anyio.run(main, ["change", "--list", "example"])
    listing = capsys.readouterr().out
    assert "story.md" in listing and "acceptance.md" in listing
    anyio.run(main, ["change", "--acceptance", "example"])
    assert capsys.readouterr().out == "- [ ] **Scenario**: Works\n"


def test_list_reports_changes_in_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".specle" / "changes").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    anyio.run(main, ["list", "--json"])

    assert json.loads(capsys.readouterr().out)["changes"] == []


def test_shared_list_filters_named_projects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from specle.project_registry import register_project

    project, shared = tmp_path / "alpha", tmp_path / "shared"
    (project / ".specle").mkdir(parents=True)
    (project / ".specle" / "specle.dir").write_text(str(shared))
    (shared / "changes" / "first").mkdir(parents=True)
    (shared / "changes" / "second").mkdir()
    for name, owner in (("first", "alpha"), ("second", "beta")):
        (shared / "changes" / name / "status.json").write_text(
            json.dumps(
                {
                    "$schema": "specle://schemas/change-status/1.0",
                    "kind": "feature",
                    "status": "defined",
                    "project": owner,
                    "created_at": 1,
                    "activated_at": None,
                    "progress": {},
                    "verification": {"status": "not-run"},
                    "review": {"status": "not-run"},
                    "delivery": None,
                    "relationships": [],
                    "dependencies": [],
                    "updated_at": 1,
                }
            )
        )
    anyio.run(register_project, shared, "alpha", project)
    anyio.run(register_project, shared, "beta", tmp_path / "beta")
    monkeypatch.chdir(project)
    anyio.run(main, ["list", "--json"])
    assert [r["name"] for r in json.loads(capsys.readouterr().out)["changes"]] == [
        "first"
    ]
    anyio.run(main, ["list", "--all", "--json"])
    assert {r["project"] for r in json.loads(capsys.readouterr().out)["changes"]} == {
        "alpha",
        "beta",
    }
    anyio.run(main, ["list", "alpha", "beta", "--json"])
    assert {r["project"] for r in json.loads(capsys.readouterr().out)["changes"]} == {
        "alpha",
        "beta",
    }
    anyio.run(main, ["list", "beta", "--json"])
    assert [r["name"] for r in json.loads(capsys.readouterr().out)["changes"]] == [
        "second"
    ]
    anyio.run(main, ["list", "--all", "--csv"])
    assert "project" in capsys.readouterr().out.splitlines()[0]
    anyio.run(main, ["list", "--all", "--markdown"])
    assert "alpha" in capsys.readouterr().out
    selector = project / ".specle" / "current-change"
    selector.write_text("second\n")
    with pytest.raises(SystemExit, match="belongs to project beta"):
        anyio.run(main, ["status"])
    with pytest.raises(SystemExit, match="belongs to project beta"):
        anyio.run(main, ["list", "--all"])
    selector.unlink()
    status_file = shared / "changes" / "second" / "status.json"
    status = json.loads(status_file.read_text())
    status["kind"] = "bugfix"
    status_file.write_text(json.dumps(status))
    sidecars = project / ".specle" / "current-sidecars"
    sidecars.write_text("second\n")
    with pytest.raises(SystemExit, match="belongs to project beta"):
        anyio.run(main, ["status"])
    with pytest.raises(SystemExit, match="belongs to project beta"):
        anyio.run(main, ["list", "--all"])
    sidecars.unlink()
    status["kind"] = "feature"
    status_file.write_text(json.dumps(status))
    (shared / "archive").mkdir()
    (shared / "changes" / "second").rename(shared / "archive" / "second")
    anyio.run(main, ["list", "--archive", "beta", "--json"])
    assert [r["name"] for r in json.loads(capsys.readouterr().out)["changes"]] == [
        "second"
    ]
    anyio.run(main, ["list", "--archive", "alpha", "--json"])
    assert json.loads(capsys.readouterr().out)["changes"] == []
    for output_format in (None, "--csv", "--markdown"):
        args = ["list", "--archive", "--all"]
        if output_format:
            args.append(output_format)
        anyio.run(main, args)
        rendered = capsys.readouterr().out
        assert "second" in rendered and "beta" in rendered
    with pytest.raises(SystemExit, match="unknown project"):
        anyio.run(main, ["list", "missing"])


def test_init_installs_and_indexes_coordination_skills(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    index = json.loads((target / ".agents/skills/specle/index.json").read_text())
    names = {skill["name"] for group in index["groups"] for skill in group["skills"]}
    for name in ("convert", "sync", "distil", "list"):
        assert name in names
        assert (target / ".agents/skills" / name / "SKILL.md").is_file()
    assert (target / ".specle" / "changes").is_dir()
    assert (target / ".agents" / "workflows" / "change-names.md").is_file()


def test_parser_accepts_init_target_and_force() -> None:
    args = build_parser().parse_args(["init", "/work/example", "--force"])

    assert args.command == "init"
    assert args.target_directory == "/work/example"
    assert args.force is True


def test_parser_requires_an_explicit_init_target() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["init"])


def test_parser_accepts_an_explicit_update_target_with_options() -> None:
    args = build_parser().parse_args(
        ["update", "/work/example", "--dry-run", "--yes", "--force"]
    )

    assert args.command == "update"
    assert args.target_directory == "/work/example"
    assert args.dry_run is True
    assert args.yes is True
    assert args.force is True


def test_update_dry_run_reports_a_valid_deployment_without_writing(
    tmp_path, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()

    anyio.run(main, ["update", str(target), "--dry-run"])

    output = capsys.readouterr().out
    assert "deployment is already current" in output
    assert "dry run: no changes made" in output


def test_matching_managed_version_keeps_local_edits(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    local = skill.read_text() + "\nLocal notes.\n"
    skill.write_text(local)
    capsys.readouterr()

    anyio.run(main, ["update", str(target)])

    assert skill.read_text() == local
    assert "deployment is already current" in capsys.readouterr().out


def test_newer_installed_skill_requires_force_even_with_yes(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    blueprint_text = skill.read_text()
    skill.write_text(
        re.sub(
            r'specle_version: "[^"\n]+"',
            'specle_version: "999.0"',
            blueprint_text,
            count=1,
        )
    )
    capsys.readouterr()

    with pytest.raises(SystemExit, match="1"):
        anyio.run(main, ["update", str(target), "--yes"])
    assert "requires --force" in capsys.readouterr().out
    assert 'specle_version: "999.0"' in skill.read_text()

    anyio.run(main, ["update", str(target), "--force"])
    assert skill.read_text() == blueprint_text


@pytest.mark.parametrize("option", ["--yes", "--force"])
def test_update_handles_unmanaged_skill_required_by_another_skill(
    tmp_path: Path, capsys, option: str
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents" / "skills/define/SKILL.md"
    skill.write_text(skill.read_text().replace("specle_managed: true\n", ""))
    capsys.readouterr()
    with pytest.raises(SystemExit):
        anyio.run(main, ["update", str(target)])
    assert "confirm replace-skill: skills/define" in capsys.readouterr().out
    anyio.run(main, ["update", str(target), option])
    assert "specle_managed: true" in skill.read_text()
    assert "updated deployment" in capsys.readouterr().out


def test_update_rejects_missing_dependency_in_projected_inventory(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents" / "skills/track/SKILL.md"
    skill.write_text(skill.read_text().replace("  - define\n", "  - absent-skill\n"))
    with pytest.raises(SystemExit, match="requires missing skill 'absent-skill'"):
        anyio.run(main, ["update", str(target), "--yes"])
    anyio.run(main, ["update", str(target), "--force", "--dry-run"])
    assert "absent-skill" in skill.read_text()
    anyio.run(main, ["update", str(target), "--force"])
    assert "  - define\n" in skill.read_text()


def test_force_repairs_invalid_installed_lifecycle(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents" / "skills/activate/SKILL.md"
    modified = skill.read_text().replace("    - paused\n", "", 1)
    skill.write_text(modified)
    with pytest.raises(SystemExit):
        anyio.run(main, ["update", str(target)])
    anyio.run(main, ["update", str(target), "--force", "--dry-run"])
    assert skill.read_text() == modified
    anyio.run(main, ["update", str(target), "--force"])
    assert "    - paused\n" in skill.read_text()


def test_force_repairs_malformed_installed_workflow_metadata(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    workflow = target / ".agents/workflows/control-directory.md"
    original = workflow.read_text()
    workflow.write_text(original.replace("name: control-directory", "name: [invalid"))

    anyio.run(main, ["update", str(target), "--force"])

    assert workflow.read_text() == original


def test_update_preserves_unowned_non_utf8_workflow(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    workflow = target / ".agents/workflows/custom.md"
    contents = b"# Project workflow\n\xff"
    workflow.write_bytes(contents)

    anyio.run(main, ["update", str(target), "--force"])

    assert workflow.read_bytes() == contents


def test_managed_non_utf8_workflow_reports_metadata_error(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    workflow = target / ".agents/workflows/control-directory.md"
    workflow.write_bytes(workflow.read_bytes() + b"\xff")

    with pytest.raises(SystemExit, match="control-directory.md.*UTF-8"):
        anyio.run(main, ["update", str(target)])


def test_force_preserves_non_utf8_workflow_of_unknown_ownership(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    workflow = target / ".agents/workflows/control-directory.md"
    contents = b"# Project-owned workflow\n\xff"
    workflow.write_bytes(contents)

    with pytest.raises(SystemExit, match="control-directory.md.*ownership"):
        anyio.run(main, ["update", str(target), "--force"])

    assert workflow.read_bytes() == contents


def test_force_init_preserves_non_utf8_workflow_of_unknown_ownership(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    workflow = target / ".agents/workflows/control-directory.md"
    contents = b"# Project-owned workflow\n\xff"
    workflow.write_bytes(contents)

    with pytest.raises(SystemExit, match="control-directory.md.*ownership"):
        anyio.run(main, ["init", str(target), "--force"])

    assert workflow.read_bytes() == contents


def test_force_dry_run_reports_replacements_and_retirements(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    skill = target / ".agents/skills/define/SKILL.md"
    edited = skill.read_text() + "\nLocal edits.\n"
    skill.write_text(edited)
    retired = target / ".agents/policies/retired.md"
    retired.write_text(
        '---\nspecle_managed: true\nspecle_version: "0.1.0"\n---\n\n# Retired\n'
    )
    capsys.readouterr()

    anyio.run(main, ["update", str(target), "--force", "--dry-run"])

    output = capsys.readouterr().out
    assert "replace: skills/define" in output
    assert "replace: policies/testing.md" in output
    assert "remove: policies/retired.md" in output
    assert skill.read_text() == edited
    assert retired.is_file()


def test_force_dry_run_describes_bypass_as_prospective(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()

    anyio.run(main, ["update", str(target), "--dry-run", "--force"])

    assert "would be bypassed" in capsys.readouterr().out


def test_update_validates_the_target_after_applying_managed_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    (target / ".agents" / "policies" / "testing.md").write_text(
        "---\nspecle_managed: true\n---\n\n# Locally modified\n"
    )
    anyio.run(main, ["update", str(target), "--yes"])

    output = capsys.readouterr().out
    assert f"validated {target.resolve()}" in output
    assert "updated deployment" in output


def test_update_reports_all_conflicts_without_mutating(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    policy = target / ".agents" / "policies" / "testing.md"
    policy.write_text("# Unmanaged policy\n")
    with pytest.raises(SystemExit) as error:
        anyio.run(main, ["update", str(target)])

    assert error.value.code == 1
    assert policy.read_text() == "# Unmanaged policy\n"
    output = capsys.readouterr().out
    assert "confirm add: policies/testing.md" in output
    assert "no changes made" in output


def test_update_yes_applies_a_reported_conflict(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    policy = target / ".agents" / "policies" / "testing.md"
    policy.write_text("# Unmanaged policy\n")

    anyio.run(main, ["update", str(target), "--yes"])

    assert "updated deployment" in capsys.readouterr().out
    assert policy.read_text() != "# Unmanaged policy\n"


def test_parser_accepts_an_explicit_validate_target() -> None:
    args = build_parser().parse_args(["validate", "/work/example", "--verbose"])

    assert args.command == "validate"
    assert args.target_directory == "/work/example"
    assert args.verbose is True


def test_parser_accepts_changes_json_and_archive() -> None:
    args = build_parser().parse_args(["list", "--archive", "--json", "--pretty"])

    assert args.command == "list"
    assert args.archive is True
    assert args.json is True
    assert args.pretty is True


def test_parser_requires_an_explicit_index_target() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["index"])


def test_changes_json_reports_active_records(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    change = target / ".specle" / "changes" / "example"
    change.mkdir(parents=True)
    change.joinpath("status.json").write_text(
        """{"$schema":"specle://schemas/change-status/1.0","kind":"feature","status":"defined","created_at":1,"activated_at":null,"progress":{},"verification":{"status":"not-run"},"review":{"status":"not-run"},"delivery":null,"relationships":[],"dependencies":[]}"""
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    result = json.loads(capsys.readouterr().out)
    assert result["collection"] == "active"
    assert result["changes"] == [
        {
            "name": "example",
            "kind": "feature",
            "status": "defined",
            "dependencies": [],
            "timestamp": 1,
            "next_action": "activate",
        }
    ]


def test_changes_json_reports_marker_suspension_without_status_mutation(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    change = target / ".specle" / "changes" / "example"
    change.mkdir(parents=True)
    change.joinpath("status.json").write_text(
        """{"$schema":"specle://schemas/change-status/1.0","kind":"feature","status":"building","created_at":1,"activated_at":null,"progress":{},"verification":{"status":"not-run"},"review":{"status":"not-run"},"delivery":null,"relationships":[],"dependencies":[]}"""
    )
    change.joinpath(".paused.json").write_text(
        """{"$schema":"specle://schemas/pause-marker/1.0","spec":"example","suspended":true,"lifecycle_status":"building","sidecars":[],"worktree":"/project","branch":"main","pause_base":"abc123","head":"abc123","phase":"stashed","stash_ref":null}"""
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["status"] == "suspended"
    assert row["next_action"] == "activate"
    assert (
        json.loads(change.joinpath("status.json").read_text())["status"] == "building"
    )


def test_status_reports_suspended_records_when_no_change_is_selected(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    change = target / ".specle" / "changes" / "example"
    change.mkdir(parents=True)
    change.joinpath("status.json").write_text(
        """{"$schema":"specle://schemas/change-status/1.0","kind":"feature","status":"building","created_at":1,"activated_at":null,"progress":{},"verification":{"status":"not-run"},"review":{"status":"not-run"},"delivery":null,"relationships":[],"dependencies":[]}"""
    )
    change.joinpath(".paused.json").write_text(
        """{"$schema":"specle://schemas/pause-marker/1.0","spec":"example","suspended":true,"lifecycle_status":"building","sidecars":[],"worktree":"/project","branch":"main","pause_base":"abc123","head":"abc123","phase":"stashed","stash_ref":null}"""
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["status"])

    output = capsys.readouterr().out
    assert "No change in progress" in output
    assert "Suspended changes" in output
    assert "example\nstatus: suspended | next: activate" in output


def test_invalid_pause_marker_is_reported_without_routing_activation(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    change = target / ".specle" / "changes" / "example"
    change.mkdir(parents=True)
    change.joinpath("status.json").write_text(
        """{"$schema":"specle://schemas/change-status/1.0","kind":"feature","status":"building","created_at":1,"activated_at":null,"progress":{},"verification":{"status":"not-run"},"review":{"status":"not-run"},"delivery":null,"relationships":[],"dependencies":[]}"""
    )
    change.joinpath(".paused.json").write_text(
        """{"$schema":"specle://schemas/pause-marker/1.0","spec":"example","suspended":true,"lifecycle_status":"building","sidecars":[]}"""
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["status"] == "building"
    assert row["next_action"] is None
    assert "invalid pause marker" in row["diagnostic"]

    anyio.run(main, ["status"])
    assert "Pause marker diagnostic:" in capsys.readouterr().out


def test_semantically_invalid_pause_marker_is_not_reported_as_suspended(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    change = target / ".specle" / "changes" / "example"
    change.mkdir(parents=True)
    change.joinpath("status.json").write_text(
        """{"$schema":"specle://schemas/change-status/1.0","kind":"feature","status":"building","created_at":1,"activated_at":null,"progress":{},"verification":{"status":"not-run"},"review":{"status":"not-run"},"delivery":null,"relationships":[],"dependencies":[]}"""
    )
    change.joinpath(".paused.json").write_text(
        """{"$schema":"specle://schemas/pause-marker/1.0","spec":"other","suspended":true,"lifecycle_status":"building","sidecars":[],"worktree":"/project","branch":"main","pause_base":"abc123","head":"abc123","phase":"stashed","stash_ref":null}"""
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["status"] == "building"
    assert row["next_action"] is None
    assert row["diagnostic"] == "invalid pause marker semantics"

    anyio.run(main, ["status"])
    output = capsys.readouterr().out
    assert "status: suspended" not in output
    assert "Pause marker diagnostic: invalid pause marker semantics" in output


def test_changes_pretty_json_uses_two_space_indentation(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)

    anyio.run(main, ["list", "--json", "--pretty"])

    assert (
        capsys.readouterr().out == '{\n  "collection": "active",\n  "changes": []\n}\n'
    )


def test_changes_text_and_csv_use_headered_dates(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "changes" / "active" / "status.json",
        kind="feature",
        status="defined",
        created_at=0,
    )
    _write_change_status(
        target / ".specle" / "archive" / "archived" / "status.json",
        kind="feature",
        status="complete",
        created_at=0,
        archived_at=86_400,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list"])

    assert capsys.readouterr().out == (
        "name\tdate\tkind\tstatus\tdependencies\tnext_action\n"
        "active\t1970-01-01\tfeature\tdefined\t—\tactivate\n"
    )

    anyio.run(main, ["list", "--archive", "--json"])

    assert json.loads(capsys.readouterr().out) == {
        "collection": "archive",
        "changes": [
            {
                "name": "archived",
                "kind": "feature",
                "status": "complete",
                "dependencies": [],
                "timestamp": 86_400,
                "next_action": None,
            }
        ],
    }

    anyio.run(main, ["list", "--archive", "--csv"])

    assert capsys.readouterr().out == (
        "name,date,kind,status,dependencies,next_action\r\n"
        "archived,1970-01-02,feature,complete,,\r\n"
    )


def test_changes_reports_spiking_next_action(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "changes" / "investigate" / "status.json",
        kind="spike",
        status="spiking",
        created_at=0,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    assert (
        json.loads(capsys.readouterr().out)["changes"][0]["next_action"] == "complete"
    )


def test_changes_reports_local_sidecars_and_stale_registry(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    _write_change_status(
        tmp_path / ".specle/changes/repair/status.json",
        kind="bugfix",
        status="building",
        created_at=0,
    )
    (tmp_path / ".specle/current-sidecars").write_text("repair\nmissing\n")
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["list", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert result["active_sidecars"] == ["repair"]
    assert result["sidecar_diagnostics"] == ["stale sidecar: missing"]
    anyio.run(main, ["list", "--csv"])
    output = capsys.readouterr()
    assert "local_active" in output.out
    assert "stale sidecar: missing" in output.err


def test_changes_rejects_invalid_registry_entries_without_echoing_them(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    (tmp_path / ".specle").mkdir()
    (tmp_path / ".specle/current-sidecars").write_text("bad\tname\n")
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["list", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert result["active_sidecars"] == []
    assert result["sidecar_diagnostics"] == ["invalid sidecar registry entry"]


@pytest.mark.parametrize("kind", ["bugfix", "refactor"])
@pytest.mark.parametrize("status", ["defined", "planned"])
def test_specs_report_activation_for_unstarted_sidecar(
    tmp_path: Path, monkeypatch, capsys, kind: str, status: str
) -> None:
    _write_change_status(
        tmp_path / ".specle/changes/repair/status.json",
        kind=kind,
        status=status,
        created_at=0,
    )
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["list", "--json"])
    assert (
        json.loads(capsys.readouterr().out)["changes"][0]["next_action"] == "activate"
    )


def test_changes_rejects_archive_records_without_archived_at(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    status_path = target / ".specle" / "archive" / "incomplete" / "status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="complete",
        created_at=0,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--archive", "--json"])

    assert json.loads(capsys.readouterr().out)["changes"][0]["timestamp"] is None


def test_changes_does_not_modify_durable_state(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    status_path = target / ".specle" / "changes" / "example" / "status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="defined",
        created_at=0,
    )
    before = status_path.read_text()
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--csv"])

    capsys.readouterr()
    assert status_path.read_text() == before


def test_changes_rejects_combined_csv_and_json() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["list", "--csv", "--json"])


def test_changes_includes_active_complete_and_orders_dependencies(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "changes" / "zeta" / "status.json",
        kind="feature",
        status="defined",
        created_at=0,
        dependencies=["first", "second"],
    )
    _write_change_status(
        target / ".specle" / "changes" / "alpha" / "status.json",
        kind="feature",
        status="defined",
        created_at=0,
    )
    _write_change_status(
        target / ".specle" / "changes" / "complete" / "status.json",
        kind="feature",
        status="complete",
        created_at=0,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list"])

    assert capsys.readouterr().out.splitlines() == [
        "name\tdate\tkind\tstatus\tdependencies\tnext_action",
        "alpha\t1970-01-01\tfeature\tdefined\t—\tactivate",
        "complete\t1970-01-01\tfeature\tcomplete\t—\tcomplete",
        "zeta\t1970-01-01\tfeature\tdefined\tfirst,second\tactivate",
    ]


def test_specs_reports_terminal_changes_and_sidecars_with_concurrency_context(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    specs = target / ".specle" / "changes"
    for name, kind, status in (
        ("parent", "feature", "complete"),
        ("fix", "bugfix", "complete"),
        ("cancelled-change", "feature", "cancelled"),
        ("cancelled-refactor", "refactor", "cancelled"),
    ):
        _write_change_status(
            specs / name / "status.json",
            kind=kind,
            status=status,
            created_at=0,
            cancelled_at=1 if status == "cancelled" else None,
            dependencies=["existing"] if name == "parent" else None,
        )
    parent_path = specs / "parent" / "status.json"
    parent = json.loads(parent_path.read_text())
    parent["relationships"] = [
        {"type": "bugfix", "change": "fix", "delivery": "with-related-change"}
    ]
    parent_path.write_text(json.dumps(parent))
    sidecar_path = specs / "fix" / "status.json"
    sidecar = json.loads(sidecar_path.read_text())
    sidecar["relationships"] = [
        {"type": "origin", "change": "parent", "delivery": "with-related-change"}
    ]
    sidecar_path.write_text(json.dumps(sidecar))
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    rows = {row["name"]: row for row in json.loads(capsys.readouterr().out)["changes"]}
    assert set(rows) == {"parent", "fix", "cancelled-change", "cancelled-refactor"}
    assert rows["parent"]["next_action"] == "complete"
    assert rows["fix"]["next_action"] == "complete"
    assert rows["cancelled-change"]["next_action"] == "sync"
    assert rows["cancelled-refactor"]["next_action"] == "sync"
    assert rows["parent"]["dependencies"] == ["existing", "fix"]
    assert json.loads(parent_path.read_text())["dependencies"] == ["existing"]


def test_specs_shows_concurrent_sidecar_when_only_sidecar_records_link(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    specs = target / ".specle" / "changes"
    _write_change_status(
        specs / "parent" / "status.json",
        kind="feature",
        status="building",
        created_at=0,
    )
    sidecar_path = specs / "fix" / "status.json"
    _write_change_status(sidecar_path, kind="bugfix", status="building", created_at=0)
    sidecar = json.loads(sidecar_path.read_text())
    sidecar["relationships"] = [
        {"type": "origin", "change": "parent", "delivery": "with-related-change"}
    ]
    sidecar_path.write_text(json.dumps(sidecar))
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    rows = {row["name"]: row for row in json.loads(capsys.readouterr().out)["changes"]}
    assert rows["parent"]["dependencies"] == ["fix"]


def test_specs_shows_locally_active_sidecar_without_a_historical_link(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    runtime = target / ".specle"
    _write_change_status(
        runtime / "changes" / "parent" / "status.json",
        kind="feature",
        status="building",
        created_at=0,
    )
    _write_change_status(
        runtime / "changes" / "fix" / "status.json",
        kind="bugfix",
        status="defined",
        created_at=0,
    )
    (runtime / "current-change").write_text("parent\n")
    (runtime / "current-sidecars").write_text("fix\n")
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    rows = {row["name"]: row for row in json.loads(capsys.readouterr().out)["changes"]}
    assert rows["parent"]["dependencies"] == ["fix"]


def test_changes_reports_empty_text_and_header_only_csv(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)

    anyio.run(main, ["list"])

    assert capsys.readouterr().out == "no active changes\n"

    anyio.run(main, ["list", "--archive", "--csv"])

    assert (
        capsys.readouterr().out == "name,date,kind,status,dependencies,next_action\r\n"
    )


def test_changes_uses_cancelled_at_when_available(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "archive" / "cancelled" / "status.json",
        kind="feature",
        status="cancelled",
        created_at=0,
        cancelled_at=86_400,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--archive", "--csv"])

    assert capsys.readouterr().out.endswith(
        "cancelled,1970-01-02,feature,cancelled,,\r\n"
    )


def test_changes_reports_non_finite_timestamps_as_diagnostics(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    status_path = target / ".specle" / "changes" / "bad" / "status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="defined",
        created_at=float("nan"),
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--csv"])

    assert capsys.readouterr().out.endswith(
        "bad,,feature,defined,,activate,invalid created_at\r\n"
    )


def test_changes_reports_malformed_records_alongside_valid_rows(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "changes" / "valid" / "status.json",
        kind="feature",
        status="defined",
        created_at=0,
    )
    invalid_path = target / ".specle" / "changes" / "invalid" / "status.json"
    invalid_path.parent.mkdir(parents=True)
    invalid_path.write_text("{")
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    rows = json.loads(capsys.readouterr().out)["changes"]
    assert [row["name"] for row in rows] == ["invalid", "valid"]
    assert rows[0]["diagnostic"] == "malformed JSON"


def test_changes_reports_schema_invalid_records_alongside_valid_rows(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle" / "changes" / "valid" / "status.json",
        kind="feature",
        status="defined",
        created_at=0,
    )
    invalid_path = target / ".specle" / "changes" / "invalid" / "status.json"
    invalid_path.parent.mkdir(parents=True)
    invalid_path.write_text('{"$schema":"specle://schemas/change-status/1.0"}')
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    rows = json.loads(capsys.readouterr().out)["changes"]
    assert [row["name"] for row in rows] == ["invalid", "valid"]
    assert rows[0]["diagnostic"] == "invalid contract"


def test_changes_reports_unrenderable_timestamps_as_diagnostic_rows(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    status_path = target / ".specle" / "changes" / "oversized" / "status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="defined",
        created_at=10**400,
    )
    monkeypatch.chdir(target)

    anyio.run(main, ["list", "--json"])

    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["timestamp"] is None
    assert row["diagnostic"] == "invalid created_at"


def test_index_regenerates_only_the_installed_index(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    index = target / ".agents" / "skills" / "specle" / "index.json"
    skill = target / ".agents" / "skills" / "define" / "SKILL.md"
    skill.write_text(
        re.sub(
            r"(?m)^description: >-\n(?:  .*\n)+",
            "description: >-\n  Local description for this installation.\n",
            skill.read_text(),
            count=1,
        )
    )
    original_skill = skill.read_text()
    index.write_text("{}\n")

    anyio.run(main, ["index", str(target)])

    groups = json.loads(index.read_text())["groups"]
    entries = [entry for group in groups for entry in group["skills"]]
    assert (
        next(entry for entry in entries if entry["name"] == "define")["description"]
        == "Local description for this installation."
    )
    assert skill.read_text() == original_skill
    assert stat.S_IMODE(index.stat().st_mode) == 0o644


def test_index_preserves_existing_index_without_a_managed_specle_skill(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    index = target / ".agents" / "skills" / "specle" / "index.json"
    index.write_text('{"previous": true}\n')
    (target / ".agents" / "skills" / "specle" / "SKILL.md").unlink()

    with pytest.raises(SystemExit):
        anyio.run(main, ["index", str(target)])

    assert index.read_text() == '{"previous": true}\n'


def test_index_preserves_a_colliding_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    directory = target / ".agents" / "skills" / "specle"
    collision = directory / ".index.json.existing.tmp"
    collision.write_text("preserve this\n")
    identifiers = iter(("existing", "fresh"))

    class Identifier:
        def __init__(self, value: str) -> None:
            self.hex = value

    monkeypatch.setattr(
        "specle.file_writing.uuid4", lambda: Identifier(next(identifiers))
    )
    anyio.run(main, ["index", str(target)])

    assert collision.read_text() == "preserve this\n"


def test_index_preserves_existing_index_with_an_invalid_managed_specle_skill(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    index = target / ".agents" / "skills" / "specle" / "index.json"
    index.write_text('{"previous": true}\n')
    (target / ".agents" / "skills" / "specle" / "SKILL.md").write_text(
        "---\nname: another-skill\nspecle_managed: true\nspecle_group: Workflow\n"
        "description: invalid\nusage: invalid\n---\n"
    )

    with pytest.raises(SystemExit):
        anyio.run(main, ["index", str(target)])

    assert index.read_text() == '{"previous": true}\n'


def test_index_rejects_a_directory_destination(tmp_path: Path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    index = target / ".agents" / "skills" / "specle" / "index.json"
    index.unlink()
    index.mkdir()

    with pytest.raises(SystemExit):
        anyio.run(main, ["index", str(target)])

    assert index.is_dir()


def _write_change_status(
    path: Path,
    *,
    kind: str,
    status: str,
    created_at: float,
    archived_at: float | None = None,
    cancelled_at: float | None = None,
    dependencies: list[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True)
    record: dict[str, object] = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": kind,
        "status": status,
        "created_at": created_at,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": dependencies or [],
    }
    if archived_at is not None:
        record["archived_at"] = archived_at
    if cancelled_at is not None:
        record["cancelled_at"] = cancelled_at
    path.write_text(json.dumps(record))


def test_parser_accepts_blueprint_validate_mode() -> None:
    args = build_parser().parse_args(["validate", "--blueprint", "--verbose"])

    assert args.command == "validate"
    assert args.target_directory is None
    assert args.blueprint is True
    assert args.verbose is True


def test_validate_requires_an_explicit_mode() -> None:
    with pytest.raises(SystemExit):
        anyio.run(main, ["validate"])


def test_validate_blueprint_mode_requires_no_installed_target(capsys) -> None:
    anyio.run(main, ["validate", "--blueprint"])

    assert "validated blueprint" in capsys.readouterr().out


@pytest.mark.parametrize("relative", ["skills/define/SKILL.md", "policies/testing.md"])
@pytest.mark.parametrize("version", [None, "not-a-version"])
def test_invalid_blueprint_version_blocks_validation_and_update(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
    relative: str,
    version: str | None,
) -> None:
    import specle.main as cli

    blueprint = tmp_path / "blueprints"
    shutil.copytree(Path(__file__).parents[1] / "src/specle/blueprints", blueprint)
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    document = blueprint / relative
    original = document.read_text()
    replacement = f'specle_version: "{version}"\n' if version else ""
    document.write_text(
        re.sub(r'specle_version: "[^"\n]+"\n', replacement, original, count=1)
    )
    before = (target / ".agents" / relative).read_text()

    async def root() -> Path:
        return blueprint

    monkeypatch.setattr(cli, "packaged_distribution_root", root)
    capsys.readouterr()
    with pytest.raises(SystemExit):
        anyio.run(main, ["validate", "--blueprint"])
    assert "version" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        anyio.run(main, ["update", str(target)])
    assert (target / ".agents" / relative).read_text() == before


@pytest.mark.parametrize("value", ['"0.2.0', "'0.2.0\""])
def test_malformed_policy_version_quotes_reject_packaged_blueprint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str, capsys
) -> None:
    import specle.main as cli

    blueprint = tmp_path / "blueprints"
    shutil.copytree(Path(__file__).parents[1] / "src/specle/blueprints", blueprint)
    policy = blueprint / "policies/testing.md"
    policy.write_text(
        re.sub(
            r'specle_version: "[^"\n]+"',
            f"specle_version: {value}",
            policy.read_text(),
            count=1,
        )
    )

    async def root() -> Path:
        return blueprint

    monkeypatch.setattr(cli, "packaged_distribution_root", root)
    with pytest.raises(SystemExit):
        anyio.run(main, ["validate", "--blueprint"])
    assert "version" in capsys.readouterr().out


def test_validate_reports_blueprint_inspection_errors_without_a_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    async def fail_scan(*_args: object, **_kwargs: object) -> None:
        raise SkillMetadataError("invalid packaged blueprint")

    monkeypatch.setattr("specle.main.scan_managed_inventory", fail_scan)

    with pytest.raises(SystemExit, match="1"):
        anyio.run(main, ["validate", "--blueprint"])

    assert capsys.readouterr().out == "invalid packaged blueprint\n"


def test_validate_rejects_combined_modes() -> None:
    with pytest.raises(SystemExit):
        anyio.run(main, ["validate", "--blueprint", "/work/example"])


def test_parser_accepts_schema_export_destination_and_force() -> None:
    args = build_parser().parse_args(["schemas", "export", "/work/schemas", "--force"])

    assert args.command == "schemas"
    assert args.schemas_command == "export"
    assert args.destination == "/work/schemas"
    assert args.force is True


def test_init_uses_the_explicit_target(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current_directory = tmp_path / "current"
    target = tmp_path / "target"
    current_directory.mkdir()
    target.mkdir()
    monkeypatch.chdir(current_directory)

    anyio.run(main, ["init", str(target)])

    assert (target / ".agents" / "skills" / "define" / "SKILL.md").is_file()
    assert not (current_directory / ".agents").exists()


@pytest.mark.anyio
async def test_init_ignores_local_change_records_and_temporary_files(
    tmp_path: Path,
) -> None:
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    await main(["init", str(tmp_path)])
    for collection in ("changes",):
        directory = anyio.Path(tmp_path) / ".specle" / collection / "example"
        await directory.mkdir(parents=True)
        for filename in (".paused.json", ".reservation.json", "random.tmp"):
            record = directory / filename
            await record.write_text("{}")
            await anyio.run_process(
                ["git", "-C", str(tmp_path), "check-ignore", "-q", str(record)]
            )
    temporary = anyio.Path(tmp_path) / ".specle" / "random.tmp"
    await temporary.write_text("")
    await anyio.run_process(
        ["git", "-C", str(tmp_path), "check-ignore", "-q", str(temporary)]
    )


def test_validate_reports_an_invalid_target_without_writing(
    tmp_path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "target"
    target.mkdir()

    with pytest.raises(SystemExit, match="1"):
        anyio.run(main, ["validate", str(target)])

    assert "installed skill inventory is unavailable" in capsys.readouterr().out
    assert not (target / ".agents").exists()


def test_validate_ignores_malformed_optional_context(tmp_path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    capsys.readouterr()
    context = target / ".specle" / "context.json"
    context.write_text("not valid json\n")

    anyio.run(main, ["validate", str(target)])

    assert capsys.readouterr().out == f"validated {target.resolve()}\n"


def test_validate_rejects_a_non_regular_generated_index(
    tmp_path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    index = target / ".agents" / "skills" / "specle" / "index.json"
    index.unlink()
    index.symlink_to(tmp_path, target_is_directory=True)

    with pytest.raises(SystemExit, match="1"):
        anyio.run(main, ["validate", str(target)])

    assert "not a regular file" in capsys.readouterr().out


def test_validate_reports_managed_inventory_drift(tmp_path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()
    anyio.run(main, ["init", str(target)])
    (target / ".agents" / "policies" / "testing.md").write_text(
        "---\nspecle_managed: true\n---\n\nmodified\n"
    )

    with pytest.raises(SystemExit, match="1"):
        anyio.run(main, ["validate", str(target)])

    assert "version drift" in capsys.readouterr().out


def test_schema_export_uses_the_explicit_destination(tmp_path, capsys) -> None:
    destination = tmp_path / "schemas"

    anyio.run(main, ["schemas", "export", str(destination)])

    assert (destination / "change-status" / "1.0.json").is_file()
    assert str(destination) in capsys.readouterr().out


def test_init_installs_the_context_policy(tmp_path, capsys) -> None:
    target = tmp_path / "target"
    target.mkdir()

    anyio.run(main, ["init", str(target)])

    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    assert (target / ".agents" / "policies" / "context.md").read_text() == (
        source / "policies" / "context.md"
    ).read_text()
    assert (target / ".agents" / "policies" / "external-inputs.md").read_text() == (
        source / "policies" / "external-inputs.md"
    ).read_text()


def test_changes_lists_names_and_rejects_invalid_dependencies(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = tmp_path / "target"
    _write_change_status(
        target / ".specle/changes/bad\tname/status.json",
        kind="feature",
        status="defined",
        created_at=0,
    )
    _write_change_status(
        target / ".specle/changes/valid/status.json",
        kind="feature",
        status="defined",
        created_at=0,
        dependencies=["bad\tdependency"],
    )
    monkeypatch.chdir(target)
    anyio.run(main, ["list"])
    output = capsys.readouterr().out
    assert "bad\\tname" in output
    assert "bad\tdependency" not in output
    assert "valid" in output
    assert "invalid dependencies" in output
    assert str(target) not in output


@pytest.mark.parametrize(
    "relative", [".specle/changes", ".specle/archive", ".agents", ".agents/skills"]
)
def test_changes_preflight_rejects_non_directory(
    tmp_path: Path, monkeypatch, relative: str
) -> None:
    bad = tmp_path / relative
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text("not a directory")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="expected a directory"):
        anyio.run(main, ["list"])


def test_changes_reports_invalid_selector(tmp_path: Path, monkeypatch) -> None:
    selector = tmp_path / ".specle/current-change"
    selector.parent.mkdir()
    selector.write_text("invalid/name\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="selector"):
        anyio.run(main, ["list"])


@pytest.mark.parametrize("archived", [False, True])
def test_specs_markdown_renders_inventory(
    tmp_path: Path, monkeypatch, capsys, archived: bool
) -> None:
    collection = "archive" if archived else "changes"
    status_path = tmp_path / ".specle" / collection / "example" / "status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="complete" if archived else "defined",
        created_at=0,
    )
    monkeypatch.chdir(tmp_path)
    args = ["list", "--markdown"] + (["--archive"] if archived else [])
    anyio.run(main, args)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith(
        "| name | date | kind | status | dependencies | next_action |"
    )
    assert lines[1].startswith("| --- |")
    assert "| example |" in lines[2]
    assert "| feature |" in lines[2]


def test_specs_markdown_empty_inventory_has_header(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["list", "--markdown"])
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert lines[0].startswith("| name | date |")
    assert lines[1].startswith("| --- |")


@pytest.mark.anyio
async def test_specs_markdown_includes_conditional_columns(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    status_path = tmp_path / ".specle/changes/example/status.json"
    _write_change_status(
        status_path,
        kind="feature",
        status="defined",
        created_at=0,
        dependencies=["bad/name"],
    )
    await anyio.Path(tmp_path / ".specle/current-sidecars").write_text("")
    monkeypatch.chdir(tmp_path)
    await main(["list", "--markdown"])
    output = capsys.readouterr().out
    assert "| local_active | diagnostic |" in output
    assert "invalid dependencies" in output


@pytest.mark.parametrize("other", ["--json", "--csv"])
def test_specs_markdown_rejects_other_formats(other: str) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["list", "--markdown", other])


def test_selected_change_next_action_uses_preparation_artifacts(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    directory = tmp_path / ".specle/changes/example"
    _write_change_status(
        directory / "status.json", kind="feature", status="defined", created_at=0
    )
    (tmp_path / ".specle/current-change").write_text("example\n")
    monkeypatch.chdir(tmp_path)
    for filename, contents, status, expected in [
        (None, "", "defined", "estimate"),
        ("estimate.md", "## T-shirt size\n\nS\n", "estimated", "tasks"),
        ("tasks.md", "- [ ] 1. Work\n", "planned", "distil"),
    ]:
        if filename:
            (directory / filename).write_text(contents)
        status_file = directory / "status.json"
        record = json.loads(status_file.read_text())
        record["status"] = status
        status_file.write_text(json.dumps(record))
        anyio.run(main, ["list", "--json"])
        assert (
            json.loads(capsys.readouterr().out)["changes"][0]["next_action"] == expected
        )


@pytest.mark.parametrize(
    "status,field,value",
    [
        ("complete", "archived_at", "invalid"),
        ("cancelled", "cancelled_at", 10**400),
        ("building", "archived_at", 100),
    ],
)
def test_archive_invalid_or_inapplicable_dates_are_empty(
    tmp_path: Path, monkeypatch, capsys, status: str, field: str, value: object
) -> None:
    status_path = tmp_path / ".specle/archive/example/status.json"
    _write_change_status(status_path, kind="feature", status=status, created_at=0)
    record = json.loads(status_path.read_text())
    record[field] = value
    status_path.write_text(json.dumps(record))
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["list", "--archive", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["timestamp"] is None


def test_index_force_reports_lifecycle_diagnostics_and_regenerates(
    tmp_path: Path, capsys
) -> None:
    anyio.run(main, ["init", str(tmp_path)])
    capsys.readouterr()
    skill = tmp_path / ".agents/skills/build/SKILL.md"
    skill.write_text(
        skill.read_text().replace(
            "    - from: building\n      to: building\n      next: verify",
            "    - from: building\n      to: building\n      next: verify\n    - from: building\n      to: building\n      next: build",
        )
    )
    index = tmp_path / ".agents/skills/specle/index.json"
    index.write_text("{}")
    with pytest.raises(SystemExit):
        anyio.run(main, ["index", str(tmp_path)])
    assert index.read_text() == "{}"
    captured = capsys.readouterr()
    assert "conflicting" in captured.err
    anyio.run(main, ["index", str(tmp_path), "--force"])
    captured = capsys.readouterr()
    assert "conflicting" in captured.err
    assert json.loads(index.read_text())["groups"]


@pytest.mark.anyio
async def test_list_reports_primary_and_sidecar_kinds(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = anyio.Path(tmp_path) / "target"
    for kind in ("chore", "docs", "feature", "release", "tooling"):
        directory = target / ".specle" / "changes" / kind
        await directory.mkdir(parents=True)
        record = {
            "$schema": "specle://schemas/change-status/1.0",
            "kind": kind,
            "status": "defined",
            "created_at": 0,
            "activated_at": None,
            "progress": {},
            "verification": {"status": "not-run"},
            "review": {"status": "not-run"},
            "delivery": None,
            "relationships": [],
            "dependencies": [],
        }
        await (directory / "status.json").write_text(json.dumps(record))
    monkeypatch.chdir(Path(target))
    await main(["list", "--json"])
    rows = json.loads(capsys.readouterr().out)["changes"]
    assert [(row["kind"], row["next_action"]) for row in rows] == [
        ("chore", "activate"),
        ("docs", "activate"),
        ("feature", "activate"),
        ("release", "activate"),
        ("tooling", "activate"),
    ]


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "release", "docs", "bugfix", "refactor"])
async def test_specs_reports_saved_kind_for_missing_pause_ref(
    tmp_path: Path, monkeypatch, capsys, kind: str
) -> None:
    target = anyio.Path(tmp_path)
    await anyio.run_process(["git", "init", "-q", str(tmp_path)])
    directory = target / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    saved = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": kind,
        "status": "building",
        "created_at": 1,
        "activated_at": 1,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    marker = {
        "$schema": "specle://schemas/pause-marker/1.0",
        "spec": "example",
        "suspended": True,
        "lifecycle_status": "building",
        "worktree": str(tmp_path),
        "branch": "main",
        "pause_base": "abc",
        "head": "abc",
        "phase": "ready",
        "stash_ref": "refs/specle/pause/missing",
        "saved_status": saved,
    }
    await (directory / ".paused.json").write_text(json.dumps(marker))
    monkeypatch.chdir(tmp_path)
    await main(["list", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert (row["kind"], row["status"], row["next_action"]) == (
        kind,
        "suspended",
        "activate",
    )


@pytest.mark.anyio
async def test_changes_reports_unsupported_kind_and_status(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    target = anyio.Path(tmp_path) / "target"
    for name, kind, status in [
        ("bad-kind", "unknown", "defined"),
        ("bad-status", "feature", "unknown"),
    ]:
        directory = target / ".specle" / "changes" / name
        await directory.mkdir(parents=True)
        record = {
            "$schema": "specle://schemas/change-status/1.0",
            "kind": kind,
            "status": status,
            "created_at": 0,
            "activated_at": None,
            "progress": {},
            "verification": {"status": "not-run"},
            "review": {"status": "not-run"},
            "delivery": None,
            "relationships": [],
            "dependencies": [],
        }
        await (directory / "status.json").write_text(json.dumps(record))
    monkeypatch.chdir(Path(target))
    await main(["list", "--json"])
    rows = json.loads(capsys.readouterr().out)["changes"]
    assert [row["diagnostic"] for row in rows] == [
        "unsupported kind",
        "unsupported status",
    ]
