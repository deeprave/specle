import anyio
import pytest

from specle.state_enums import (
    SELECTED_CHANGE_KINDS,
    ChangeKind,
    ChangeStatus,
    ManagedSkill,
)


@pytest.mark.parametrize("name", ["feature", "tooling", "chore"])
def test_primary_kinds_use_the_selected_change_lifecycle(name: str) -> None:
    kind = ChangeKind.from_string(name)
    assert kind is not None
    assert kind in SELECTED_CHANGE_KINDS
    assert kind.is_workflow_kind()
    assert not kind.is_sidecar()


def test_enum_values_convert_without_raising() -> None:
    for enum in (ChangeKind, ChangeStatus, ManagedSkill):
        for value in enum:
            assert enum.from_string(str(value)) is value


def test_terminal_status_group() -> None:
    assert ChangeStatus.COMPLETE.is_terminal()
    assert ChangeStatus.CANCELLED.is_terminal()
    assert not ChangeStatus.DEFINED.is_terminal()
    assert {str(value) for value in ChangeStatus if value.is_terminal()} == {
        "complete",
        "cancelled",
    }


def test_schema_matches_enums_without_version_bump() -> None:

    from specle.schema_registry import load_schema

    async def check() -> None:
        schema = await load_schema("specle://schemas/change-status/1.0")
        assert set(schema["properties"]["status"]["enum"]) == {
            str(item) for item in ChangeStatus
        }
        assert set(schema["properties"]["kind"]["enum"]) == {
            str(item) for item in ChangeKind
        }

    anyio.run(check)


@pytest.mark.anyio
async def test_legacy_record_rejects_unsupported_values(tmp_path) -> None:
    import json

    from specle.change_state import read_change_state

    record = anyio.Path(tmp_path) / ".specle" / "changes" / "example"
    await record.mkdir(parents=True)
    data = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "unknown",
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
    await (record / "status.json").write_text(json.dumps(data))
    snapshot = await read_change_state(tmp_path)
    assert not snapshot.active
    assert "unsupported kind" in snapshot.active_issues[0].diagnostic


def test_packaged_skill_inventory_detects_missing_and_extra() -> None:

    from specle.inventory import packaged_skill_diagnostics

    names = {str(skill) for skill in ManagedSkill}
    assert anyio.run(packaged_skill_diagnostics, names) == ()
    issues = anyio.run(packaged_skill_diagnostics, names - {"build"} | {"unexpected"})
    assert any("build" in issue and "missing" in issue for issue in issues)
    assert any("unexpected" in issue for issue in issues)


@pytest.mark.anyio
async def test_current_schema_records_and_unsupported_status(tmp_path) -> None:
    import json

    from specle.change_state import read_change_state

    root = anyio.Path(tmp_path) / ".specle" / "changes"
    record = {
        "$schema": "specle://schemas/change-status/1.0",
        "project": "example-project",
        "kind": "docs",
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
    for name in ("valid", "invalid"):
        directory = root / name
        await directory.mkdir(parents=True)
        value = dict(record)
        if name == "invalid":
            value["status"] = "invented"
        await (directory / "status.json").write_text(json.dumps(value))
    snapshot = await read_change_state(tmp_path)
    assert [r.name for r in snapshot.active] == ["valid"]
    assert ((await snapshot.active[0].status())[0] or {})["kind"] is ChangeKind.DOCS
    assert ((await snapshot.active[0].status())[0] or {})[
        "project"
    ] == "example-project"
    assert ((await snapshot.active[0].status())[0] or {})[
        "status"
    ] is ChangeStatus.DEFINED
    assert (
        json.loads(json.dumps((await snapshot.active[0].status())[0]))["status"]
        == "defined"
    )
    assert "unsupported status" in snapshot.active_issues[0].diagnostic


def test_skill_metadata_uses_enums_and_preserves_custom_skill_names(tmp_path) -> None:
    from specle.inventory import _read_skill_metadata

    text = """---
name: build
specle_managed: true
specle_group: Implementation
description: Build work
usage: Use for work
requires:
  - verify
  - custom-skill
lifecycle:
  accepts:
    - planned
  transitions:
    - from:
        status: planned
        kind: feature
      to: building
      next: verify
---
"""
    meta = _read_skill_metadata(tmp_path / "SKILL.md", text)
    assert meta.name is ManagedSkill.BUILD
    assert meta.requires == (ManagedSkill.VERIFY, "custom-skill")
    assert meta.requires[0] is ManagedSkill.VERIFY
    assert meta.lifecycle is not None
    assert meta.lifecycle.accepts[0] is ChangeStatus.PLANNED
    assert meta.lifecycle.transitions[0].source.kind is ChangeKind.FEATURE
    assert meta.lifecycle.transitions[0].next_skill is ManagedSkill.VERIFY


def test_workflow_kind_and_preparation_groups() -> None:
    assert ChangeKind.FEATURE.is_workflow_kind()
    assert ChangeKind.BUGFIX.is_sidecar()
    assert ChangeKind.REFACTOR.is_sidecar()
    assert ChangeKind.DOCS.is_sidecar()
    assert ChangeKind.DOCS.is_workflow_kind()
    assert ChangeKind.RELEASE.is_workflow_kind()
    assert ChangeStatus.ESTIMATED.is_preparation()
    assert not ChangeStatus.BUILDING.is_preparation()


def test_lifecycle_metadata_accepts_docs_and_release_kinds(
    tmp_path,
) -> None:
    import pytest

    from specle.inventory import (
        SkillMetadataError,
        _parse_lifecycle,
        _parse_lifecycle_state,
    )

    with pytest.raises(SkillMetadataError, match="unsupported lifecycle status"):
        _parse_lifecycle({"accepts": ["unknown"]}, tmp_path)
    for kind in ("docs", "release"):
        assert (
            _parse_lifecycle_state({"status": "defined", "kind": kind}, tmp_path).kind
            == kind
        )


def test_lifecycle_diagnostics_show_string_values(tmp_path) -> None:
    from specle.inventory import _read_skill_metadata, analyse_lifecycle

    text = """---
name: build
specle_managed: true
specle_group: Implementation
description: Build work
usage: Use for work
lifecycle:
  accepts:
    - planned
  transitions:
    - from: planned
      to: building
      next: verify
---
"""
    skill = _read_skill_metadata(tmp_path / "SKILL.md", text)
    diagnostics = analyse_lifecycle((skill,)).diagnostics
    missing = next(
        item.message for item in diagnostics if item.code == "missing-next-skill"
    )
    assert "'planned'" in missing and "'verify'" in missing
