"""Behaviour of the spec artifact display command."""

import json
from pathlib import Path

import anyio
import pytest

from specle.change_state import (
    ChangeStateError,
    read_active_sidecars,
    read_change_state,
    resolve_optional_spec,
)
from specle.main import _show_current_context, build_parser, main


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = anyio.Path(tmp_path) / ".specle"
    record = root / "changes" / "example"
    await record.mkdir(parents=True)
    data = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
        "status": "defined",
        "created_at": 0,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
        "extension": {
            "enabled": True,
            "items": [],
            "nested": {"value": 1.5},
            "label": "yes",
        },
    }
    await (record / "status.json").write_text(json.dumps(data))
    for name in ("story", "requirements", "design", "capabilities", "tasks"):
        await (record / f"{name}.md").write_text(f"# {name}\n")
    await (root / "current-change").write_text("example\n")
    await (root / "capability").mkdir()
    await (root / "capability" / "inventory.md").write_text("# inventory\n")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("option", "expected"),
    [
        ("--story", "story"),
        ("--requirements", "requirements"),
        ("--design", "design"),
        ("--capabilities", "capabilities"),
        ("--tasks", "tasks"),
    ],
)
async def test_spec_artifact_explicit_and_selected(
    workspace: Path, capsys, option: str, expected: str
) -> None:
    for args in (["change", option, "example"], ["change", option]):
        await main(args)
        assert capsys.readouterr().out == f"# {expected}\n"


@pytest.mark.anyio
async def test_optional_spec_resolver_uses_explicit_or_selected_spec(
    workspace: Path,
) -> None:
    selected = await resolve_optional_spec(workspace, None)
    explicit = await resolve_optional_spec(workspace, "example")

    assert selected.name == "example"
    assert explicit.name == "example"


@pytest.mark.anyio
async def test_optional_spec_resolver_preserves_explicit_archived_lookup(
    workspace: Path,
) -> None:
    root = anyio.Path(workspace) / ".specle"
    await (root / "archive").mkdir()
    await (root / "changes/example").rename(root / "archive/example")

    archived = await resolve_optional_spec(workspace, "example")

    assert archived.name == "example"
    assert archived.archived is True


@pytest.mark.anyio
async def test_optional_spec_resolver_reports_missing_selection(
    workspace: Path,
) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()

    with pytest.raises(ChangeStateError, match="no change selected"):
        await resolve_optional_spec(workspace, None)


async def _add_sidecar(workspace: Path, name: str) -> None:
    record = anyio.Path(workspace) / ".specle/changes" / name
    await record.mkdir()
    await (record / "status.json").write_text(
        json.dumps(
            {
                "$schema": "specle://schemas/change-status/1.0",
                "kind": "bugfix",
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
        )
    )


async def _add_record(workspace: Path, name: str, *, kind: str, status: str) -> None:
    record = anyio.Path(workspace) / ".specle/changes" / name
    await record.mkdir()
    await (record / "status.json").write_text(
        json.dumps(
            {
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
        )
    )


@pytest.mark.anyio
async def test_current_spec_context_renders_selection_and_sidecars_in_registry_order(
    workspace: Path, capsys
) -> None:
    await _add_sidecar(workspace, "second-sidecar")
    await _add_sidecar(workspace, "first-sidecar")
    await (anyio.Path(workspace) / ".specle/current-sidecars").write_text(
        "second-sidecar\nfirst-sidecar\n"
    )

    await _show_current_context(workspace)

    assert capsys.readouterr().out == (
        "example\n  ├ second-sidecar\n  └ first-sidecar\n"
    )


@pytest.mark.anyio
async def test_sorted_sidecar_reader_retains_existing_ordering_contract(
    workspace: Path,
) -> None:
    await _add_sidecar(workspace, "second-sidecar")
    await _add_sidecar(workspace, "first-sidecar")
    await (anyio.Path(workspace) / ".specle/current-sidecars").write_text(
        "second-sidecar\nfirst-sidecar\n"
    )

    snapshot = await read_change_state(workspace, tolerant_archive_dates=True)
    _, sidecars, diagnostics = await read_active_sidecars(workspace, snapshot)

    assert sidecars == ("first-sidecar", "second-sidecar")
    assert diagnostics == ()


@pytest.mark.anyio
async def test_selected_active_change_allows_sidecars_at_complete_status(
    workspace: Path, capsys
) -> None:
    status_path = anyio.Path(workspace) / ".specle/changes/example/status.json"
    status = json.loads(await status_path.read_text())
    status["status"] = "complete"
    await status_path.write_text(json.dumps(status))
    await _add_sidecar(workspace, "first-sidecar")
    await _add_sidecar(workspace, "second-sidecar")
    await (anyio.Path(workspace) / ".specle/current-sidecars").write_text(
        "first-sidecar\nsecond-sidecar\n"
    )
    snapshot = await read_change_state(workspace)
    _, sidecars, diagnostics = await read_active_sidecars(workspace, snapshot)
    assert sidecars == ("first-sidecar", "second-sidecar")
    assert diagnostics == ()
    await main(["list", "--json"])
    rows = json.loads(capsys.readouterr().out)["changes"]
    change = next(row for row in rows if row["name"] == "example")
    assert change["status"] == "complete"
    assert change["next_action"] == "complete"


@pytest.mark.anyio
async def test_current_spec_context_renders_dash_without_selection(
    workspace: Path, capsys
) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()

    await _show_current_context(workspace)

    assert capsys.readouterr().out == "-\n"


@pytest.mark.anyio
async def test_one_sidecar_can_be_active_without_a_selected_change(
    workspace: Path, capsys
) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()
    await _add_sidecar(workspace, "repair")
    await (anyio.Path(workspace) / ".specle/current-sidecars").write_text("repair\n")

    await _show_current_context(workspace)

    assert capsys.readouterr().out == "-\n  └ repair\n"


@pytest.mark.anyio
async def test_current_spec_context_reports_invalid_and_stale_sidecars(
    workspace: Path, capsys
) -> None:
    await _add_sidecar(workspace, "valid-sidecar")
    await _add_record(workspace, "normal-change", kind="feature", status="defined")
    await _add_record(workspace, "finished-sidecar", kind="bugfix", status="complete")
    await (anyio.Path(workspace) / ".specle/current-sidecars").write_text(
        "valid-sidecar\ninvalid entry\nvalid-sidecar\nmissing-sidecar\n"
        "normal-change\nfinished-sidecar\n"
    )

    await _show_current_context(workspace)

    assert capsys.readouterr().out == (
        "example\n"
        "  └ valid-sidecar\n"
        "diagnostic: invalid sidecar registry entry\n"
        "diagnostic: duplicate sidecar registry entry\n"
        "diagnostic: stale sidecar: missing-sidecar\n"
        "diagnostic: stale sidecar: normal-change\n"
        "diagnostic: stale sidecar: finished-sidecar\n"
    )


@pytest.mark.anyio
async def test_current_spec_context_reports_unreadable_sidecar_registry_without_mutation(
    workspace: Path, capsys
) -> None:
    registry = anyio.Path(workspace) / ".specle/current-sidecars"
    await registry.mkdir()

    await _show_current_context(workspace)

    assert (
        capsys.readouterr().out == "example\ndiagnostic: unreadable sidecar registry\n"
    )
    assert await registry.is_dir()


@pytest.mark.anyio
async def test_spec_status_displays_yaml(workspace: Path, capsys) -> None:
    await main(["change", "--status", "example"])
    result = capsys.readouterr().out
    assert "dependencies: []" in result
    assert "activated_at: null" in result
    assert "extension:" in result


@pytest.mark.anyio
async def test_spec_status_reports_pause_marker_semantics(
    workspace: Path, capsys
) -> None:
    marker = (
        '{"$schema":"specle://schemas/pause-marker/1.0","spec":"example",'
        '"suspended":true,"lifecycle_status":"defined",'
        '"sidecars":[],"worktree":"/project",'
        '"branch":"main","pause_base":"abc123","head":"abc123",'
        '"phase":"ready","stash_ref":null}'
    )
    await (anyio.Path(workspace) / ".specle/changes/example/.paused.json").write_text(
        marker
    )

    await main(["change", "--status", "example"])

    result = capsys.readouterr().out
    assert "suspension: suspended" in result
    assert "next_action: activate" in result


@pytest.mark.anyio
async def test_bare_spec_displays_current_context(workspace: Path, capsys) -> None:
    await main(["change"])
    assert capsys.readouterr().out == "example\n"


@pytest.mark.anyio
async def test_named_spec_displays_explicit_context(workspace: Path, capsys) -> None:
    await (anyio.Path(workspace) / ".specle/capability/example.md").write_text(
        "# capability\n"
    )

    await main(["change", "example"])

    assert capsys.readouterr().out == "# story\n"


@pytest.mark.anyio
async def test_named_spec_reports_spec_lookup_error(workspace: Path) -> None:
    with pytest.raises(
        SystemExit, match="no active or archived change named 'missing'"
    ):
        await main(["change", "missing"])


@pytest.mark.anyio
async def test_capability_lists_records_in_filename_order(
    workspace: Path, capsys
) -> None:
    capability = anyio.Path(workspace) / ".specle/capability"
    await (capability / "delivery.md").write_text("# delivery\n")

    await main(["capability"])

    assert capsys.readouterr().out == "delivery\ninventory\n"


@pytest.mark.anyio
async def test_capability_lists_no_records_without_error(
    workspace: Path, capsys
) -> None:
    capability = anyio.Path(workspace) / ".specle/capability"
    await (capability / "inventory.md").unlink()

    await main(["capability"])

    assert capsys.readouterr().out == ""


@pytest.mark.anyio
async def test_capability_displays_a_named_record(workspace: Path, capsys) -> None:
    await main(["capability", "inventory"])

    assert capsys.readouterr().out == "# inventory\n"


@pytest.mark.anyio
async def test_capability_reports_invalid_and_missing_records(workspace: Path) -> None:
    with pytest.raises(SystemExit, match="valid capability name"):
        await main(["capability", "../inventory"])
    with pytest.raises(SystemExit, match="capability not found: missing"):
        await main(["capability", "missing"])


@pytest.mark.anyio
async def test_capability_reports_unreadable_record(workspace: Path) -> None:
    path = anyio.Path(workspace) / ".specle/capability/inventory.md"
    await path.write_bytes(b"\xff")

    with pytest.raises(SystemExit, match="cannot read capability inventory"):
        await main(["capability", "inventory"])


def test_capability_is_listed_in_cli_help() -> None:
    assert "capability" in build_parser().format_help()


@pytest.mark.anyio
async def test_spec_reads_archived_record_and_reports_duplicate(
    workspace: Path, capsys
) -> None:
    root = anyio.Path(workspace) / ".specle"
    await (root / "archive").mkdir()
    await (root / "changes/example").rename(root / "archive/example")
    await main(["change", "--story", "example"])
    assert capsys.readouterr().out == "# story\n"
    await (root / "changes/example").mkdir()
    await (root / "changes/example/status.json").write_text(
        await (root / "archive/example/status.json").read_text()
    )
    with pytest.raises(SystemExit, match="duplicate"):
        await main(["change", "--story", "example"])


@pytest.mark.anyio
async def test_archive_move_preserves_optional_reference_material(
    workspace: Path,
) -> None:
    root = anyio.Path(workspace) / ".specle"
    references = root / "changes/example/references"
    await references.mkdir()
    source = references / "background.md"
    await source.write_text("# Background\n")
    await (root / "archive").mkdir()

    await (root / "changes/example").rename(root / "archive/example")

    archived_reference = root / "archive/example/references/background.md"
    assert await archived_reference.read_text() == "# Background\n"


@pytest.mark.anyio
@pytest.mark.parametrize("archived", [False, True])
@pytest.mark.parametrize("invalid_status", [None, "not json"])
async def test_spec_document_available_when_status_invalid(
    workspace: Path, capsys, archived: bool, invalid_status: str | None
) -> None:
    root = anyio.Path(workspace) / ".specle"
    record = root / "changes/example"
    if archived:
        await (root / "archive").mkdir()
        record = await record.rename(root / "archive/example")
    status = record / "status.json"
    if invalid_status is None:
        await status.unlink()
    else:
        await status.write_text(invalid_status)
    await main(["change", "--story", "example"])
    assert capsys.readouterr().out == "# story\n"
    await main(["change", "--story"])
    assert capsys.readouterr().out == "# story\n"
    with pytest.raises(SystemExit, match="missing|invalid|JSON"):
        await main(["change", "--status", "example"])


@pytest.mark.anyio
async def test_spec_duplicate_detected_when_one_status_invalid(workspace: Path) -> None:
    root = anyio.Path(workspace) / ".specle"
    record = root / "archive/example"
    await record.mkdir(parents=True)
    await (record / "status.json").write_text("invalid")
    with pytest.raises(SystemExit, match="duplicate"):
        await main(["change", "--story", "example"])


@pytest.mark.anyio
async def test_spec_lookup_ignores_unrelated_status_records(
    workspace: Path, capsys
) -> None:
    unrelated = anyio.Path(workspace) / ".specle/changes/unrelated"
    await unrelated.mkdir()
    await (unrelated / "status.json").write_text('{"created_at":' + "9" * 5000 + "}")
    for args in (["change", "--story", "example"], ["change", "--story"]):
        await main(args)
        assert capsys.readouterr().out == "# story\n"


@pytest.mark.anyio
async def test_spec_reports_missing_and_invalid_artifacts(workspace: Path) -> None:
    with pytest.raises(
        SystemExit, match="no active or archived change named 'missing'"
    ):
        await main(["change", "missing"])
    with pytest.raises(SystemExit, match="invalid change name"):
        await main(["change", "../inventory"])
    await (anyio.Path(workspace) / ".specle/changes/example/tasks.md").unlink()
    with pytest.raises(SystemExit, match="example has no artifact: tasks.md"):
        await main(["change", "--tasks", "example"])


@pytest.mark.anyio
async def test_spec_list_displays_readable_artifacts_in_standard_order(
    workspace: Path, capsys
) -> None:
    await main(["change", "--list"])

    assert capsys.readouterr().out == (
        "example has:\n"
        "  story.md\n"
        "  requirements.md\n"
        "  design.md\n"
        "  capabilities.md\n"
        "  tasks.md\n"
        "  status.json\n"
    )


@pytest.mark.anyio
async def test_spec_list_requires_a_selected_or_explicit_spec(workspace: Path) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()

    with pytest.raises(SystemExit, match="no change selected"):
        await main(["change", "--list"])


@pytest.mark.anyio
async def test_spec_list_omits_missing_and_unreadable_artifacts(
    workspace: Path, capsys
) -> None:
    record = anyio.Path(workspace) / ".specle/changes/example"
    await (record / "requirements.md").unlink()
    await (record / "tasks.md").write_bytes(b"\xff")

    await main(["change", "example", "--list"])

    assert capsys.readouterr().out == (
        "example has:\n  story.md\n  design.md\n  capabilities.md\n  status.json\n"
    )


@pytest.mark.anyio
async def test_spec_options_are_exclusive(workspace: Path) -> None:
    with pytest.raises(SystemExit):
        await main(["change", "--tasks", "--story"])
    with pytest.raises(SystemExit):
        await main(["change", "--list", "--tasks"])


@pytest.mark.anyio
async def test_spec_without_selection_reports_error(workspace: Path) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()
    with pytest.raises(SystemExit, match="no change selected"):
        await main(["change", "--story"])


@pytest.mark.anyio
async def test_spec_reports_unreadable_artifact(workspace: Path) -> None:
    path = anyio.Path(workspace) / ".specle/changes/example/tasks.md"
    await path.write_bytes(b"\xff")
    with pytest.raises(SystemExit, match="cannot read artifact"):
        await main(["change", "--tasks", "example"])


@pytest.mark.anyio
async def test_spec_preserves_document_and_worktree(workspace: Path, capsys) -> None:
    path = anyio.Path(workspace) / ".specle/changes/example/story.md"
    source = "# Content\n\nNo added newline"
    await path.write_text(source)
    before = (await path.stat()).st_mtime_ns
    await main(["change", "--story", "example"])
    assert capsys.readouterr().out == source
    assert await path.read_text() == source
    assert (await path.stat()).st_mtime_ns == before
