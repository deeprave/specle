"""Behaviour of the spec artifact display command."""

import json
from pathlib import Path

import anyio
import pytest

from specle.main import main


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = anyio.Path(tmp_path) / ".specle"
    record = root / "specs" / "example"
    await record.mkdir(parents=True)
    data = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "change",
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
    for name in ("spec", "requirements", "design", "capabilities", "tasks"):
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
        ("--spec", "spec"),
        ("--requirements", "requirements"),
        ("--design", "design"),
        ("--capability", "capabilities"),
        ("--tasks", "tasks"),
    ],
)
async def test_spec_artifact_explicit_and_selected(
    workspace: Path, capsys, option: str, expected: str
) -> None:
    for args in (["spec", option, "example"], ["spec", option]):
        await main(args)
        assert capsys.readouterr().out == f"# {expected}\n"


@pytest.mark.anyio
async def test_spec_status_displays_yaml(workspace: Path, capsys) -> None:
    await main(["spec", "--status", "example"])
    result = capsys.readouterr().out
    assert "dependencies: []" in result
    assert "activated_at: null" in result
    assert "extension:" in result


@pytest.mark.anyio
async def test_spec_displays_named_capability(workspace: Path, capsys) -> None:
    await main(["spec", "inventory"])
    assert capsys.readouterr().out == "# inventory\n"


@pytest.mark.anyio
async def test_spec_reads_archived_record_and_reports_duplicate(
    workspace: Path, capsys
) -> None:
    root = anyio.Path(workspace) / ".specle"
    await (root / "archive").mkdir()
    await (root / "specs/example").rename(root / "archive/example")
    await main(["spec", "--spec", "example"])
    assert capsys.readouterr().out == "# spec\n"
    await (root / "specs/example").mkdir()
    await (root / "specs/example/status.json").write_text(
        await (root / "archive/example/status.json").read_text()
    )
    with pytest.raises(SystemExit, match="duplicate"):
        await main(["spec", "--spec", "example"])


@pytest.mark.anyio
async def test_archive_move_preserves_optional_reference_material(
    workspace: Path,
) -> None:
    root = anyio.Path(workspace) / ".specle"
    references = root / "specs/example/references"
    await references.mkdir()
    source = references / "background.md"
    await source.write_text("# Background\n")
    await (root / "archive").mkdir()

    await (root / "specs/example").rename(root / "archive/example")

    archived_reference = root / "archive/example/references/background.md"
    assert await archived_reference.read_text() == "# Background\n"


@pytest.mark.anyio
@pytest.mark.parametrize("archived", [False, True])
@pytest.mark.parametrize("invalid_status", [None, "not json"])
async def test_spec_document_available_when_status_invalid(
    workspace: Path, capsys, archived: bool, invalid_status: str | None
) -> None:
    root = anyio.Path(workspace) / ".specle"
    record = root / "specs/example"
    if archived:
        await (root / "archive").mkdir()
        record = await record.rename(root / "archive/example")
    status = record / "status.json"
    if invalid_status is None:
        await status.unlink()
    else:
        await status.write_text(invalid_status)
    await main(["spec", "--spec", "example"])
    assert capsys.readouterr().out == "# spec\n"
    await main(["spec", "--spec"])
    assert capsys.readouterr().out == "# spec\n"
    with pytest.raises(SystemExit, match="missing|invalid|JSON"):
        await main(["spec", "--status", "example"])


@pytest.mark.anyio
async def test_spec_duplicate_detected_when_one_status_invalid(workspace: Path) -> None:
    root = anyio.Path(workspace) / ".specle"
    record = root / "archive/example"
    await record.mkdir(parents=True)
    await (record / "status.json").write_text("invalid")
    with pytest.raises(SystemExit, match="duplicate"):
        await main(["spec", "--spec", "example"])


@pytest.mark.anyio
async def test_spec_lookup_ignores_unrelated_status_records(
    workspace: Path, capsys
) -> None:
    unrelated = anyio.Path(workspace) / ".specle/specs/unrelated"
    await unrelated.mkdir()
    await (unrelated / "status.json").write_text('{"created_at":' + "9" * 5000 + "}")
    for args in (["spec", "--spec", "example"], ["spec", "--spec"]):
        await main(args)
        assert capsys.readouterr().out == "# spec\n"


@pytest.mark.anyio
async def test_spec_reports_missing_and_invalid_artifacts(workspace: Path) -> None:
    with pytest.raises(SystemExit, match="not found|missing"):
        await main(["spec", "missing"])
    with pytest.raises(SystemExit):
        await main(["spec", "../inventory"])
    await (anyio.Path(workspace) / ".specle/specs/example/tasks.md").unlink()
    with pytest.raises(SystemExit, match="missing"):
        await main(["spec", "--tasks", "example"])


@pytest.mark.anyio
async def test_spec_options_are_exclusive(workspace: Path) -> None:
    with pytest.raises(SystemExit):
        await main(["spec", "--tasks", "--spec"])


@pytest.mark.anyio
async def test_spec_without_selection_reports_error(workspace: Path) -> None:
    await (anyio.Path(workspace) / ".specle/current-change").unlink()
    with pytest.raises(SystemExit, match="no spec selected"):
        await main(["spec", "--spec"])


@pytest.mark.anyio
async def test_spec_reports_unreadable_artifact(workspace: Path) -> None:
    path = anyio.Path(workspace) / ".specle/specs/example/tasks.md"
    await path.write_bytes(b"\xff")
    with pytest.raises(SystemExit, match="cannot read artifact"):
        await main(["spec", "--tasks", "example"])


@pytest.mark.anyio
async def test_spec_preserves_document_and_worktree(workspace: Path, capsys) -> None:
    path = anyio.Path(workspace) / ".specle/specs/example/spec.md"
    source = "# Content\n\nNo added newline"
    await path.write_text(source)
    before = (await path.stat()).st_mtime_ns
    await main(["spec", "--spec", "example"])
    assert capsys.readouterr().out == source
    assert await path.read_text() == source
    assert (await path.stat()).st_mtime_ns == before
