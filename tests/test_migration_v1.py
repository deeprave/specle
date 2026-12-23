import json
from pathlib import Path

import anyio
import pytest

from specle.main import main
from specle.migration_v1 import (
    guidance_to_retire,
    install_claude_link,
    install_guidance,
    pending_records,
)


@pytest.mark.anyio
async def test_update_upgrades_installed_metadata_from_earlier_release(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = anyio.Path(tmp_path) / "project"
    await target.mkdir()
    await main(["init", str(target)])
    skill = target / ".agents" / "skills" / "activate" / "SKILL.md"
    current = await skill.read_text()
    previous = current.replace("kind: feature", "kind: earlier-kind").replace(
        "lifecycle:\n", "future_extension:\n  enabled: true\nlifecycle:\n", 1
    )
    await skill.write_text(previous)
    record = target / ".specle" / "specs" / "example"
    await record.mkdir(parents=True)
    await (record / "spec.md").write_text("# Existing work\n")

    await main(["update", str(target)])

    assert await skill.read_text() == current
    guidance = target / ".agents" / "skills" / "migrate-from-v1" / "SKILL.md"
    assert "Migrate version 1" in await guidance.read_text()
    assert "version 1 records require migration" in capsys.readouterr().out


@pytest.mark.anyio
async def test_pending_records_include_moved_and_archived_work(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path)
    for collection, name in (
        ("specs", "original"),
        ("changes", "interrupted"),
        ("archive", "archived"),
    ):
        directory = root / collection / name
        await directory.mkdir(parents=True, exist_ok=True)
        await (directory / "spec.md").write_text("Overview\n")
    completed = root / "changes" / "finished"
    await completed.mkdir(parents=True)
    await (completed / "story.md").write_text("Story\n")

    assert set(await pending_records(tmp_path)) == {
        tmp_path / "specs" / "original",
        tmp_path / "changes" / "interrupted",
        tmp_path / "archive" / "archived",
    }


@pytest.mark.anyio
async def test_migration_guidance_installs_from_packaged_documents(
    tmp_path: Path,
) -> None:
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "migration"
    target = tmp_path / "project"
    await anyio.Path(target).mkdir()

    await install_guidance(source, target)
    await install_guidance(source, target)

    for relative in (
        "skills/migrate-from-v1/SKILL.md",
        "policies/migration-from-v1.md",
    ):
        assert await (anyio.Path(target) / ".agents" / relative).read_text() == (
            await (anyio.Path(source) / relative).read_text()
        )


@pytest.mark.anyio
async def test_migration_link_installation_resumes_after_owner_record_is_written(
    tmp_path: Path,
) -> None:
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "migration"
    target = tmp_path / "project"
    root = anyio.Path(target)
    await root.mkdir()
    await (root / "CLAUDE.md").write_text("# Claude\n")
    await install_guidance(source, target)
    marker = root / ".agents/skills/migrate-from-v1/.claude-link-created"
    await marker.write_text("created by Specle\n")

    await install_claude_link(target)

    link = root / ".claude/skills/migrate-from-v1"
    assert await link.readlink() == Path("../../.agents/skills/migrate-from-v1")
    assert link in await guidance_to_retire(source, target)


@pytest.mark.anyio
@pytest.mark.parametrize("collection", ["changes", "archive"])
async def test_update_detects_a_moved_change_awaiting_final_story_rename(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    collection: str,
) -> None:
    target = tmp_path / "project"
    await anyio.Path(target).mkdir()
    await main(["init", str(target)])
    record = anyio.Path(target) / ".specle" / collection / "interrupted"
    await record.mkdir()
    await (record / "spec.md").write_text("# Recovered story\n")
    await (record / "status.json").write_text(
        json.dumps(
            {
                "$schema": "specle://schemas/change-status/1.0",
                "kind": "tooling",
                "status": "cancelled" if collection == "archive" else "defined",
                "created_at": 1,
                "activated_at": None,
                "progress": {},
                "verification": {"status": "not-run"},
                "review": {"status": "not-run"},
                "delivery": None,
                "relationships": [],
                "dependencies": [],
            }
        )
    )

    await main(["update", str(target)])
    assert "migration required" in capsys.readouterr().out
    await (record / "spec.md").rename(record / "story.md")
    await main(["validate", str(target)])
    assert "retired migration guidance" in capsys.readouterr().out
    monkeypatch.chdir(target)
    await main(["change", "--story", "interrupted"])
    assert capsys.readouterr().out == "# Recovered story\n"


@pytest.mark.anyio
@pytest.mark.parametrize("force", [False, True])
async def test_update_preserves_project_files_beside_previous_managed_skill(
    tmp_path: Path, force: bool
) -> None:
    target = tmp_path / "project"
    await anyio.Path(target).mkdir()
    await main(["init", str(target)])
    old_name = "previous-managed"
    legacy = anyio.Path(target) / ".agents" / "skills" / old_name
    await legacy.mkdir()
    await (legacy / "SKILL.md").write_text(
        f'---\nname: {old_name}\nspecle_managed: true\nspecle_version: "1.0.0"\n'
        "specle_group: Coordination\ndescription: Inventory.\nusage: List work.\n---\n"
    )
    notes = legacy / "project-notes.md"
    await notes.write_text("Project-owned material\n")

    await main(["update", str(target), *(["--force"] if force else [])])

    assert await notes.read_text() == "Project-owned material\n"
    assert await (anyio.Path(target) / ".agents/skills/list/SKILL.md").is_file()


@pytest.mark.anyio
@pytest.mark.parametrize("claude_late", [False, True])
async def test_update_installs_guidance_when_a_v1_record_is_present(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    claude_late: bool,
) -> None:
    target = tmp_path / "project"
    await anyio.Path(target).mkdir()
    if not claude_late:
        await (anyio.Path(target) / "CLAUDE.md").write_text("# Claude\n")
    await main(["init", str(target)])
    record = anyio.Path(target) / ".specle" / "specs" / "old-change"
    await record.mkdir(parents=True)
    await (record / "spec.md").write_text("# Existing work\n")
    original_status = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "change",
        "status": "defined",
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    await (record / "status.json").write_text(json.dumps(original_status))
    archived = anyio.Path(target) / ".specle" / "archive" / "old-archived"
    await archived.mkdir()
    await (archived / "spec.md").write_text("# Archived work\n")
    await (archived / "status.json").write_text(
        json.dumps({**original_status, "status": "cancelled"})
    )

    await main(["update", str(target)])

    skill = anyio.Path(target) / ".agents" / "skills" / "migrate-from-v1" / "SKILL.md"
    policy = anyio.Path(target) / ".agents" / "policies" / "migration-from-v1.md"
    assert "Migrate version 1" in await skill.read_text()
    assert "Migration from version 1" in await policy.read_text()
    if claude_late:
        await (anyio.Path(target) / "CLAUDE.md").write_text("# Claude\n")
    await main(["update", str(target)])
    link = anyio.Path(target) / ".claude" / "skills" / "migrate-from-v1"
    assert await link.readlink() == Path("../../.agents/skills/migrate-from-v1")
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "migration"
    assert link in await guidance_to_retire(source, target)
    assert "Migrate version 1" in await skill.read_text()
    assert "Migration from version 1" in await policy.read_text()
    await main(["update", str(target), "--force"])
    assert "Migrate version 1" in await skill.read_text()

    changes = anyio.Path(target) / ".specle" / "changes"
    await changes.mkdir(exist_ok=True)
    converted_status = {**original_status, "kind": "feature"}
    await (record / "status.json").write_text(json.dumps(converted_status))
    migrated = changes / "old-change"
    await record.rename(migrated)
    await (migrated / "spec.md").rename(migrated / "story.md")
    await (archived / "status.json").write_text(
        json.dumps({**converted_status, "status": "cancelled"})
    )
    await (archived / "spec.md").rename(archived / "story.md")
    await main(["validate", str(target)])
    assert "retired migration guidance" in capsys.readouterr().out

    monkeypatch.chdir(target)
    await main(["list", "--json"])
    active = json.loads(capsys.readouterr().out)["changes"]
    assert [(item["name"], item["kind"], item["next_action"]) for item in active] == [
        ("old-change", "feature", "activate")
    ]
    await main(["list", "--archive", "--json"])
    archived_rows = json.loads(capsys.readouterr().out)["changes"]
    assert [(item["name"], item["kind"], item["status"]) for item in archived_rows] == [
        ("old-archived", "feature", "cancelled")
    ]
