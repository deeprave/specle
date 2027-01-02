import json
from pathlib import Path

import anyio
import pytest

import specle.reconcile as reconciliation
from specle.change_record import ChangeRecord, ChangeStateError, is_change_name
from specle.collection_locks import collection_lock
from specle.main import main
from specle.reconcile import (
    ReconcileError,
    analyse,
    keep_archive,
    rename_active,
    repair_status,
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_selector_reconciliation_waits_for_specs_collection(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    spec = root / "changes" / "Example"
    await spec.mkdir(parents=True)
    await (spec / "status.json").write_text(
        json.dumps({"kind": "feature", "status": "defined", "created_at": 1})
    )
    selector = root / "current-change"
    await selector.write_text("Example\n")
    started = anyio.Event()
    finished = anyio.Event()

    async def rename() -> None:
        started.set()
        await rename_active(tmp_path, "Example", "new-example")
        finished.set()

    async with anyio.create_task_group() as tasks:
        async with collection_lock(tmp_path / ".specle/changes/.lock", exclusive=True):
            tasks.start_soon(rename)
            await started.wait()
            await anyio.sleep(0.1)
            assert await selector.read_text() == "Example\n"
        with anyio.fail_after(5):
            await finished.wait()
    assert await selector.read_text() == "new-example\n"


def test_spec_names_require_lowercase() -> None:
    assert is_change_name("add-exemple-42")
    assert not is_change_name("Add-example")
    assert not is_change_name("-example-")
    assert not is_change_name("_example")
    assert not is_change_name("\u0301example")
    assert not is_change_name("example\u0301")


@pytest.mark.anyio
async def test_discovery_ignores_hidden_collection_entries(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for collection in ("changes", "archive"):
        hidden = root / collection / ".example.tmp"
        await hidden.mkdir(parents=True)
        await (hidden / "status.json").write_text("incomplete")
    spec = root / "changes" / "example"
    await spec.mkdir()
    await (spec / "status.json").write_text(
        json.dumps(
            {
                "$schema": "specle://schemas/change-status/1.0",
                "kind": "feature",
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
        )
    )
    diagnostics: list[str] = []
    records, issues = await ChangeRecord.discover(tmp_path, False, diagnostics)
    assert [record.name for record in records] == ["example"]
    assert issues == [] and diagnostics == []
    assert await reconciliation.collisions(tmp_path) == []


@pytest.mark.anyio
async def test_diagnosis_scores_progress_and_keeps_details_concise(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, status, updated in (
        ("changes", "building", 30),
        ("archive", "defined", 10),
    ):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": status,
                    "created_at": 1,
                    "updated_at": updated,
                }
            )
        )
    await (root / "changes/example/story.md").write_text("live spec")
    await (root / "archive/example/design.md").write_text("archived design")
    await (root / "changes/example/review-findings.json").write_text(
        json.dumps({"items": [{"id": "one", "decision": "accept"}]})
    )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose"])
    output = capsys.readouterr().out
    assert "keep-active" in output and "Reason:" in output and "design.md" in output


@pytest.mark.anyio
async def test_estimate_and_findings_contribute_to_evidence(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": "planned",
                    "created_at": 1,
                    "updated_at": 1,
                }
            )
        )
    await (root / "changes/example/estimate.md").write_text("M")
    await (root / "changes/example/review-findings.json").write_text(
        json.dumps({"items": [{"id": "f", "decision": "accept"}]})
    )
    report = await analyse(tmp_path, "example")
    assert report["recommendation"] == "keep-active"


@pytest.mark.anyio
async def test_status_progress_outweighs_weak_file_observations(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        status = {
            "kind": "feature",
            "status": "planned",
            "created_at": 1,
            "updated_at": 1,
            "progress": {
                "tasks_completed": 4 if location == "changes" else 0,
                "tasks_total": 4,
            },
            "verification": {"status": "pass" if location == "changes" else "not-run"},
        }
        await (folder / "status.json").write_text(json.dumps(status))
        await (folder / "story.md").write_text(
            "short" if location == "changes" else "a much longer document"
        )
    report = await analyse(tmp_path, "example")
    assert report["recommendation"] == "keep-active"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "extra",
    [
        {"verification": {"status": "pass"}},
        {"verification": {"status": "passed"}},
        {"review": {"status": "pass"}},
        {"review": {"status": "passed"}},
        {"delivery": {"commit": "abc123"}},
        {
            "delivery": {
                "completion": {
                    "reference": "pr-1",
                    "head_branch": "work",
                    "target_branch": "main",
                }
            }
        },
    ],
)
async def test_recorded_status_outcomes_influence_recommendation(
    tmp_path: Path, extra: dict
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        status = {
            "kind": "feature",
            "status": "planned",
            "created_at": 1,
            "updated_at": 1,
        }
        if location == "changes":
            status.update(extra)
        await (folder / "status.json").write_text(json.dumps(status))
    assert (await analyse(tmp_path, "example"))["recommendation"] == "keep-active"


@pytest.mark.anyio
async def test_changed_findings_without_direction_remain_uncertain(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": "planned",
                    "created_at": 1,
                    "updated_at": 1,
                }
            )
        )
        await (folder / "review-findings.json").write_text(
            json.dumps(
                {"items": [{"id": "f", "decision": "accept", "detail": location}]}
            )
        )
    report = await analyse(tmp_path, "example")
    assert report["classification"] == "uncertain"
    assert report["findings_difference"]["changed"] == ["f"]


@pytest.mark.anyio
async def test_undecided_findings_and_filesystem_times_alone_do_not_choose_winner(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": "planned",
                    "created_at": 1,
                    "updated_at": 1,
                }
            )
        )
    await (root / "changes/example/review-findings.json").write_text(
        json.dumps({"items": [{"id": str(i)} for i in range(8)]})
    )
    await (root / "changes/example/notes.md").write_text("more text")
    await (root / "archive/example/notes.md").write_text("old")
    assert (await analyse(tmp_path, "example"))["classification"] == "uncertain"


@pytest.mark.anyio
async def test_selected_keep_reports_files_removed_even_if_alternative(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, state in (("changes", "planned"), ("archive", "complete")):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    await (root / "archive/example/history.md").write_text("history")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example", "--keep-active"])
    assert "history.md" in capsys.readouterr().out


@pytest.mark.anyio
async def test_unified_repair_fixes_status_and_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, contents in (
        ("changes", "{"),
        ("archive", '{"kind":"feature","status":"complete"}'),
    ):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(contents)
    folder = root / "archive/Other"
    await folder.mkdir(parents=True)
    await (folder / "status.json").write_text("{}")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example", "--repair"])
    output = capsys.readouterr().out
    assert "status-repaired" in output and "Other" in output
    assert (
        json.loads(await (root / "changes/example/status.json").read_text())["status"]
        == "complete"
    )
    assert await (root / "archive/other/status.json").read_text() == "{}"


@pytest.mark.anyio
async def test_multiple_active_rename_requires_explicit_copy_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = anyio.Path(tmp_path / ".specle/changes/ss")
    await folder.mkdir(parents=True)
    await (folder / "status.json").write_text("{}")

    async def discovered(root: Path) -> list[dict]:
        return [
            {
                "name": "ss",
                "copies": [
                    {"name": "ss", "location": "active"},
                    {"name": "ß", "location": "active"},
                ],
                "invalid_names": [],
            }
        ]

    monkeypatch.setattr("specle.main.collisions", discovered)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="explicit.*active"):
        await main(["reconcile", "diagnose", "--rename-active", "other"])
    assert await (folder / "status.json").read_text() == "{}"


@pytest.mark.anyio
@pytest.mark.parametrize("location", ["changes", "archive"])
async def test_multiple_copies_produce_actionable_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, location: str
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    first = root / location / "example"
    second = root / location / "other"
    for folder in (first, second):
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text("{}")
    original = reconciliation._matches

    async def matches(directory: Path, name: str) -> list[anyio.Path]:
        if directory == tmp_path / ".specle" / location:
            return [first, second]
        return await original(directory, name)

    monkeypatch.setattr(reconciliation, "_matches", matches)
    result = await analyse(tmp_path, "example")
    assert result["recommendation"] and "copies" in result["diagnostics"][0]
    with pytest.raises(ReconcileError, match="multiple copies"):
        await keep_archive(tmp_path, "example")
    with pytest.raises(ReconcileError, match="multiple copies"):
        await reconciliation.keep_active(tmp_path, "example")


@pytest.mark.anyio
@pytest.mark.parametrize("winner", ["active", "archive"])
async def test_duplicate_removed_before_survivor_name_repaired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, winner: str
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, state in (("changes", "planned"), ("archive", "complete")):
        folder = root / location / "Foo"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    await (root / "current-change").write_text("Foo\n")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "foo", f"--keep-{winner}"])
    record = await ChangeRecord.locate(tmp_path, "foo")
    assert record.archived == (winner == "archive")
    if winner == "active":
        assert await (root / "current-change").read_text() == "foo\n"


@pytest.mark.anyio
@pytest.mark.parametrize("location", ["changes", "archive"])
async def test_standalone_uppercase_name_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, location: str
) -> None:
    folder = anyio.Path(tmp_path / ".specle" / location / "Example")
    await folder.mkdir(parents=True)
    await (folder / "status.json").write_text("{}")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "--repair"])
    assert await (folder.parent / "example/status.json").read_text() == "{}"


@pytest.mark.anyio
async def test_unrelated_duplicate_keeps_ambiguous_selector_during_auto_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, name, state in (
        ("changes", "Foo", "planned"),
        ("archive", "Foo", "complete"),
        ("changes", "other", "planned"),
        ("archive", "other", "complete"),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    await (root / "current-change").write_text("Foo\n")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "other", "--keep-active"])
    assert await (root / "current-change").read_text() == "Foo\n"
    assert await (root / "archive/Foo/status.json").read_text()


@pytest.mark.anyio
async def test_list_and_diagnose_single_collision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, state in (("changes", "planned"), ("archive", "complete")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "list"])
    assert "example" in capsys.readouterr().out
    await main(["reconcile", "diagnose"])
    output = capsys.readouterr().out
    assert "example" in output and "keep-archive" in output


@pytest.mark.anyio
async def test_diagnosis_reports_unique_findings_and_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, state, finding in (
        ("changes", "planned", "active-finding"),
        ("archive", "complete", "archive-finding"),
    ):
        folder = anyio.Path(tmp_path / ".specle" / location / "example")
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
        await (folder / "review-findings.json").write_text(
            json.dumps({"items": [{"id": finding}]})
        )
    await (anyio.Path(tmp_path) / ".specle/changes/example/notes.md").write_text(
        "notes"
    )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose"])
    output = capsys.readouterr().out
    assert "notes.md" in output and "Recommended action:" in output
    result = await analyse(tmp_path, "example")
    assert result["findings_difference"]["active_only"] == ["active-finding"]
    assert result["findings_difference"]["archive_only"] == ["archive-finding"]


@pytest.mark.anyio
@pytest.mark.parametrize("one_sided", [True, False])
async def test_diagnosis_shows_one_sided_and_changed_findings(
    tmp_path: Path, one_sided: bool
) -> None:
    for location, state in (("changes", "planned"), ("archive", "complete")):
        folder = anyio.Path(tmp_path / ".specle" / location / "example")
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
        if location == "changes" or not one_sided:
            await (folder / "review-findings.json").write_text(
                json.dumps({"items": [{"id": "shared", "decision": location}]})
            )
    result = await analyse(tmp_path, "example")
    if one_sided:
        assert result["findings_difference"]["active_only"] == ["shared"]
    else:
        assert result["findings_difference"]["changed"] == ["shared"]


@pytest.mark.anyio
async def test_reconcile_lists_uppercase_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    await anyio.Path(tmp_path / ".specle/changes/Example").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "list"])
    assert "Example" in capsys.readouterr().out


@pytest.mark.anyio
async def test_reconcile_renames_uppercase_spec(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    directory = anyio.Path(tmp_path / ".specle/changes/Example")
    await directory.mkdir(parents=True)
    await (directory / "status.json").write_text("{}")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "Example", "--rename-active", "example"])
    capsys.readouterr()
    assert (
        await (anyio.Path(tmp_path) / ".specle/changes/example/status.json").read_text()
        == "{}"
    )


@pytest.mark.anyio
async def test_modifying_reconcile_repairs_free_uppercase_archive_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, name, state in (
        ("changes", "example", "planned"),
        ("archive", "example", "complete"),
        ("archive", "Other", "complete"),
    ):
        directory = root / location / name
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example", "--keep-active"])
    assert "Other" in capsys.readouterr().out
    assert await (root / "archive/other/status.json").read_text()


@pytest.mark.anyio
async def test_keep_active_removes_uppercase_archive_without_renaming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, name, state in (
        ("changes", "example", "planned"),
        ("archive", "Example", "complete"),
    ):
        directory = root / location / name
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example", "--keep-active"])
    assert "active-retained" in capsys.readouterr().out
    assert not (await ChangeRecord.locate(tmp_path, "example")).archived


@pytest.mark.anyio
@pytest.mark.parametrize("winner", ["active", "archive"])
async def test_cli_keeps_selected_record_without_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    winner: str,
) -> None:
    for location, state in (("changes", "planned"), ("archive", "complete")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
        await (directory / "story.md").write_text(location)
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", f"--keep-{winner}"])
    capsys.readouterr()
    record = await ChangeRecord.locate(tmp_path, "example")
    assert record.archived == (winner == "archive")
    assert await (anyio.Path(record.directory) / "story.md").read_text() == (
        "archive" if winner == "archive" else "changes"
    )


@pytest.mark.anyio
async def test_cli_repair_status_infers_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, data in (
        ("changes", "{"),
        ("archive", '{"kind":"feature","status":"complete"}'),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(data)
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "--repair"])
    assert "archive" in capsys.readouterr().out
    assert (
        json.loads(
            await (
                anyio.Path(tmp_path) / ".specle/changes/example/status.json"
            ).read_text()
        )["status"]
        == "complete"
    )


@pytest.mark.anyio
@pytest.mark.parametrize("terminal", ["complete", "cancelled"])
async def test_terminal_archive_is_authoritative_with_differing_artifacts(
    tmp_path: Path, terminal: str
) -> None:
    active = anyio.Path(tmp_path / ".specle/changes/Example")
    archive = anyio.Path(tmp_path / ".specle/archive/example")
    await active.mkdir(parents=True)
    await archive.mkdir(parents=True)
    await (active / "status.json").write_text(
        json.dumps(
            {"kind": "feature", "created_at": 1, "status": "planned", "updated_at": 2}
        )
    )
    await (archive / "status.json").write_text(
        json.dumps(
            {"kind": "feature", "created_at": 1, "status": terminal, "updated_at": 3}
        )
    )
    await (active / "story.md").write_text("old")
    await (archive / "story.md").write_text("revised")
    await (active / "note.md").write_text("keep")
    result = await analyse(tmp_path, "example")
    assert result["classification"] == "archive-authoritative"
    assert result["artifacts"]["different"] == ["story.md"]
    assert result["artifacts"]["active_only"] == ["note.md"]
    assert await (active / "note.md").read_text() == "keep"


@pytest.mark.anyio
async def test_conflicting_identity_requires_user_choice(tmp_path: Path) -> None:
    for location, created in (("changes", 1), ("archive", 2)):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": created, "status": "complete"})
        )
    assert (await analyse(tmp_path, "example"))[
        "classification"
    ] == "different-identities"


@pytest.mark.anyio
@pytest.mark.parametrize("invalid", ["bad", True, None, 10**400])
async def test_invalid_creation_date_is_not_an_identity_conflict(
    tmp_path: Path, invalid: object
) -> None:
    for location, created, state in (
        ("changes", invalid, "planned"),
        ("archive", 1, "complete"),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": created, "status": state})
        )
    report = await analyse(tmp_path, "example")
    assert report["classification"] == "uncertain"
    assert any("creation date" in diagnostic for diagnostic in report["diagnostics"])


@pytest.mark.anyio
async def test_creation_conflict_is_independent_of_kind(tmp_path: Path) -> None:
    for location, created, kind in (("changes", 1, None), ("archive", 2, "feature")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": kind, "created_at": created, "status": "planned"})
        )
    report = await analyse(tmp_path, "example")
    assert report["classification"] == "different-identities"
    assert report["recommendation"] == "rename-active"


@pytest.mark.anyio
async def test_digit_limit_failure_reports_unavailable_status_and_references(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    active = root / "changes/example"
    archive = root / "archive/example"
    unrelated = root / "changes/unrelated"
    for directory in (active, archive, unrelated):
        await directory.mkdir(parents=True)
    oversized = '{"created_at":' + "9" * 5000 + "}"
    await (active / "status.json").write_text(oversized)
    await (unrelated / "status.json").write_text(oversized)
    await (active / "extra.json").write_text(oversized)
    await (archive / "status.json").write_text(
        '{"kind":"feature","created_at":1,"status":"complete"}'
    )
    report = await analyse(tmp_path, "example")
    assert report["classification"] == "uncertain"
    assert any(
        "active status is missing or malformed" in d for d in report["diagnostics"]
    )
    assert any("unrelated" in d for d in report["diagnostics"])
    assert any("extra.json" in d for d in report["diagnostics"])
    snapshot = await ChangeRecord.snapshot(tmp_path)
    assert any("duplicate change name" in d for d in snapshot.diagnostics)
    assert any("malformed JSON" in d for d in snapshot.diagnostics)


@pytest.mark.anyio
async def test_corrupt_status_does_not_hide_duplicate_or_block_report(
    tmp_path: Path,
) -> None:
    for location, contents in (
        ("changes", "{"),
        ("archive", '{"kind":"feature","created_at":1,"status":"complete"}'),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(contents)
    report = await analyse(tmp_path, "example")
    assert report["classification"] == "uncertain"
    assert any("malformed" in item for item in report["diagnostics"])
    snapshot = await ChangeRecord.snapshot(tmp_path)
    assert any("duplicate change name" in item for item in snapshot.diagnostics)
    with pytest.raises(ChangeStateError, match="duplicate"):
        await ChangeRecord.locate(tmp_path, "example")


@pytest.mark.anyio
async def test_repair_corrupt_status_from_valid_counterpart(tmp_path: Path) -> None:
    valid = {
        "$schema": "specle://schemas/change-status/1.0",
        "kind": "feature",
        "status": "complete",
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }
    valid.pop("$schema")  # Valid JSON may have drifted from the schema.
    for location, contents in (("changes", "{"), ("archive", json.dumps(valid))):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(contents)
    await repair_status(tmp_path, "example")
    assert (
        json.loads(
            await (
                anyio.Path(tmp_path) / ".specle/changes/example/status.json"
            ).read_text()
        )
        == valid
    )
    with pytest.raises(ReconcileError, match="exactly one usable"):
        await repair_status(tmp_path, "example")


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("active_date", "archive_date", "expected"),
    [(None, None, "archive-authoritative"), (4, 3, "archive-authoritative")],
)
async def test_chronology_uses_only_available_dates(
    tmp_path: Path, active_date: int | None, archive_date: int | None, expected: str
) -> None:
    for location, state, date in (
        ("changes", "planned", active_date),
        ("archive", "complete", archive_date),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "created_at": 1,
                    "status": state,
                    "updated_at": date,
                }
            )
        )
    report = await analyse(tmp_path, "example")
    assert report["classification"] == expected
    if active_date is None:
        assert any("date is unavailable" in entry for entry in report["diagnostics"])


@pytest.mark.anyio
async def test_active_case_collision_can_be_renamed_by_exact_copy(
    tmp_path: Path,
) -> None:
    for name in ("Example", "example"):
        directory = anyio.Path(tmp_path / ".specle/changes" / name)
        await directory.mkdir(parents=True, exist_ok=True)
    if (
        len(
            [
                entry
                async for entry in (anyio.Path(tmp_path) / ".specle/changes").iterdir()
            ]
        )
        != 2
    ):
        pytest.skip("filesystem does not support case-distinct directories")
    result = await analyse(tmp_path, "example")
    assert result["classification"] == "active-collision"
    await rename_active(tmp_path, "Example", "other")
    assert (await ChangeRecord.locate(tmp_path, "other")).name == "other"
    assert (await ChangeRecord.locate(tmp_path, "example")).name == "example"


@pytest.mark.anyio
async def test_active_collision_rename_updates_exact_references_and_reports_ambiguous(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    selected = root / "changes/Example"
    parent = root / "changes/parent"
    await selected.mkdir(parents=True)
    await parent.mkdir(parents=True)
    await (selected / "status.json").write_text("{}")
    await (parent / "status.json").write_text(
        json.dumps(
            {
                "dependencies": ["Example", "example", "EXAMPLE"],
                "relationships": [{"change": "Example"}],
            }
        )
    )
    await (root / "current-change").write_text("Example\n")
    await (root / "current-sidecars").write_text("example\nEXAMPLE\n")

    async def collision(root_path: Path, name: str) -> dict:
        return {
            "classification": "active-collision",
            "active_copies": [
                {"name": "Example", "path": str(selected), "status": {}},
                {
                    "name": "example",
                    "path": str(root / "changes/example"),
                    "status": {},
                },
            ],
        }

    monkeypatch.setattr(reconciliation, "analyse", collision)
    warnings = await rename_active(tmp_path, "Example", "other")
    record = json.loads(await (parent / "status.json").read_text())
    assert record["dependencies"] == ["other", "example", "EXAMPLE"]
    assert record["relationships"][0]["change"] == "other"
    assert await (root / "current-change").read_text() == "other\n"
    assert await (root / "current-sidecars").read_text() == "example\nEXAMPLE\n"
    assert any("EXAMPLE" in warning for warning in warnings)


@pytest.mark.anyio
async def test_cli_reports_duplicate_without_changing_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, status in (("changes", "defined"), ("archive", "cancelled")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": status})
        )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example"])
    result = capsys.readouterr().out
    assert "archive-authoritative" in result
    assert await (anyio.Path(tmp_path) / ".specle/changes/example/status.json").exists()


@pytest.mark.anyio
async def test_failed_archive_recovery_restores_records_and_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for location, state in (("changes", "planned"), ("archive", "complete")):
        folder = anyio.Path(tmp_path / ".specle" / location / "example")
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": state})
        )
    root = anyio.Path(tmp_path / ".specle")
    await (root / "changes/example/extra.md").write_text("valuable")
    await (root / "current-change").write_text("example\n")

    async def fail_removal(path: anyio.Path) -> None:
        await (path / "extra.md").unlink()
        raise OSError("simulated removal failure")

    monkeypatch.setattr(reconciliation, "_remove_tree", fail_removal)
    with pytest.raises(OSError, match="simulated"):
        await keep_archive(tmp_path, "example")
    assert await (root / "changes/example/extra.md").read_text() == "valuable"
    assert (await (root / "current-change").read_text()).strip() == "example"
    assert (await analyse(tmp_path, "example"))["artifacts"]["active_only"] == [
        "extra.md"
    ]


@pytest.mark.anyio
@pytest.mark.parametrize("archive_created", [None, 2])
async def test_rename_updates_live_references_and_preserves_archive(
    tmp_path: Path,
    archive_created: int | None,
) -> None:
    for location, name, record in (
        (
            "changes",
            "example",
            {
                "kind": "bugfix",
                "created_at": 1,
                "status": "defined",
                "relationships": [
                    {
                        "change": "parent",
                        "type": "origin",
                        "delivery": "with-related-change",
                    }
                ],
            },
        ),
        (
            "archive",
            "example",
            {
                "kind": "bugfix" if archive_created is None else "feature",
                "created_at": archive_created,
                "status": "complete",
                "relationships": [{"change": "other", "type": "origin"}],
            },
        ),
        (
            "changes",
            "parent",
            {
                "kind": "feature",
                "created_at": 3,
                "status": "building",
                "dependencies": ["example"],
                "relationships": [
                    {
                        "change": "example",
                        "type": "bugfix",
                        "delivery": "with-related-change",
                    }
                ],
            },
        ),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / name)
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(json.dumps(record))
    root = anyio.Path(tmp_path / ".specle")
    await (root / "current-change").write_text("example\n")
    await (root / "current-sidecars").write_text("example\n")
    warnings = await rename_active(tmp_path, "example", "fix-example")
    parent = json.loads(await (root / "changes/parent/status.json").read_text())
    assert parent["dependencies"] == ["example"]
    assert parent["relationships"][0]["change"] == "fix-example"
    assert any("ambiguous" in warning for warning in warnings)
    assert (await (root / "current-change").read_text()).strip() == "fix-example"
    assert (await (root / "current-sidecars").read_text()).strip() == "fix-example"
    assert (await ChangeRecord.locate(tmp_path, "example")).archived
    assert not (await ChangeRecord.locate(tmp_path, "fix-example")).archived


@pytest.mark.anyio
async def test_reconcile_rename_updates_session_association(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for collection, status in (("changes", "defined"), ("archive", "complete")):
        directory = root / collection / "example"
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": status, "created_at": 1})
        )
    session = root / "sessions" / "example.json"
    await session.parent.mkdir()
    await session.write_text(
        json.dumps(
            {
                "spec": "example",
                "worktree": str(tmp_path),
                "branch": "main",
                "session_id": "stable",
                "revision": "old",
            }
        )
    )
    await (root / "context.json").write_text(
        json.dumps({"todos": [{"change": "example"}]})
    )
    capability = root / "capability" / "inventory.md"
    await capability.parent.mkdir()
    await capability.write_text(
        "# Inventory\n\n## Pending changes\n\n### example\n\nWork\n"
    )
    story = root / "changes" / "example" / "story.md"
    await story.write_text("See `.specle/changes/example/story.md`.\n")

    await rename_active(tmp_path, "example", "new-example")

    renamed = json.loads(await (root / "sessions" / "new-example.json").read_text())
    assert renamed["spec"] == "new-example"
    assert renamed["session_id"] == "stable"
    assert renamed["revision"] != "old"
    assert not await session.exists()
    assert (
        json.loads(await (root / "context.json").read_text())["todos"][0]["change"]
        == "new-example"
    )
    assert "### new-example" in await capability.read_text()
    assert (
        ".specle/changes/new-example/story.md"
        in await (root / "changes" / "new-example" / "story.md").read_text()
    )


@pytest.mark.anyio
async def test_reconcile_rename_refuses_paused_target(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for collection, status in (("changes", "defined"), ("archive", "complete")):
        directory = root / collection / "example"
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": status, "created_at": 1})
        )
    marker = root / "changes" / "example" / ".paused.json"
    await marker.write_text(json.dumps({"spec": "example", "stash_ref": None}))

    with pytest.raises(ReconcileError, match="paused"):
        await rename_active(tmp_path, "example", "new-example")

    assert await marker.exists()


@pytest.mark.anyio
@pytest.mark.parametrize("invalid", ["kind", "type", "delivery", "duplicate"])
async def test_rename_preserves_incompatible_reciprocal_links(
    tmp_path: Path, invalid: str
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    sidecar = {
        "kind": "bugfix",
        "created_at": 1,
        "status": "defined",
        "relationships": [
            {"change": "parent", "type": "origin", "delivery": "with-related-change"}
        ],
    }
    parent = {
        "kind": "feature",
        "relationships": [
            {"change": "example", "type": "bugfix", "delivery": "with-related-change"}
        ],
    }
    if invalid == "kind":
        parent["kind"] = "refactor"
    if invalid == "type":
        parent["relationships"][0]["type"] = "refactor"
    if invalid == "delivery":
        parent["relationships"][0]["delivery"] = "other"
    if invalid == "duplicate":
        parent["relationships"].append(dict(parent["relationships"][0]))
    for location, name, data in (
        ("changes", "example", sidecar),
        (
            "archive",
            "example",
            {
                "kind": "feature",
                "created_at": 2,
                "status": "complete",
                "relationships": [],
            },
        ),
        ("changes", "parent", parent),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(data))
    warnings = await rename_active(tmp_path, "example", "fix-example")
    assert (
        json.loads(await (root / "changes/parent/status.json").read_text())[
            "relationships"
        ][0]["change"]
        == "example"
    )
    assert any("ambiguous relationship" in warning for warning in warnings)


@pytest.mark.anyio
async def test_rename_parent_updates_reciprocal_sidecar(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path / ".specle")
    parent = {
        "kind": "feature",
        "created_at": 1,
        "status": "planned",
        "relationships": [
            {"change": "fix-issue", "type": "bugfix", "delivery": "with-related-change"}
        ],
    }
    sidecar = {
        "kind": "bugfix",
        "relationships": [
            {"change": "example", "type": "origin", "delivery": "with-related-change"}
        ],
    }
    for location, name, data in (
        ("changes", "example", parent),
        (
            "archive",
            "example",
            {
                "kind": "feature",
                "created_at": 2,
                "status": "complete",
                "relationships": [],
            },
        ),
        ("changes", "fix-issue", sidecar),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(data))
    await rename_active(tmp_path, "example", "new-example")
    result = json.loads(await (root / "changes/fix-issue/status.json").read_text())
    assert result["relationships"][0]["change"] == "new-example"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "archive_status",
    [
        None,
        "{",
        '{"kind":"feature","created_at":2,"status":"complete"}',
        '{"kind":"bugfix","created_at":1,"status":"complete"}',
        '{"kind":"feature","created_at":2,"status":"complete","relationships":[{"change":"other"}]}',
        '{"kind":"feature","created_at":2,"status":"complete","relationships":[{"change":"","type":"origin"}]}',
    ],
)
async def test_rename_preserves_link_without_archive_relationship_evidence(
    tmp_path: Path, archive_status: str | None
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, name, data in (
        (
            "changes",
            "example",
            json.dumps(
                {
                    "kind": "bugfix",
                    "status": "defined",
                    "created_at": 1,
                    "relationships": [
                        {
                            "change": "parent",
                            "type": "origin",
                            "delivery": "with-related-change",
                        }
                    ],
                }
            ),
        ),
        ("archive", "example", archive_status),
        (
            "changes",
            "parent",
            json.dumps(
                {
                    "kind": "feature",
                    "relationships": [
                        {
                            "change": "example",
                            "type": "bugfix",
                            "delivery": "with-related-change",
                        }
                    ],
                }
            ),
        ),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        if data is not None:
            await (folder / "status.json").write_text(data)
    await (root / "current-change").write_text("example\n")
    warnings = await rename_active(tmp_path, "example", "fix-example")
    parent = json.loads(await (root / "changes/parent/status.json").read_text())
    assert parent["relationships"][0]["change"] == "example"
    assert any("ambiguous relationship" in warning for warning in warnings)
    assert await (root / "current-change").read_text() == "fix-example\n"


@pytest.mark.anyio
async def test_rename_preserves_relationship_also_claimed_by_archive(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, name, status in (
        (
            "changes",
            "example",
            {
                "kind": "bugfix",
                "created_at": 1,
                "status": "defined",
                "relationships": [{"change": "parent", "type": "origin"}],
            },
        ),
        (
            "archive",
            "example",
            {
                "kind": "feature",
                "created_at": 2,
                "status": "complete",
                "relationships": [{"change": "parent", "type": "origin"}],
            },
        ),
        (
            "changes",
            "parent",
            {"relationships": [{"change": "example", "type": "bugfix"}]},
        ),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(status))
    await (root / "current-change").write_text("example\n")
    warnings = await rename_active(tmp_path, "example", "fix-example")
    parent = json.loads(await (root / "changes/parent/status.json").read_text())
    assert parent["relationships"][0]["change"] == "example"
    assert any("ambiguous relationship" in warning for warning in warnings)
    assert await (root / "current-change").read_text() == "fix-example\n"


@pytest.mark.anyio
@pytest.mark.parametrize("format_arg", ["--json", "--csv", "--markdown", ""])
async def test_specs_reports_uppercase_record_without_case_folding(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    format_arg: str,
) -> None:
    for location, name, state in (
        ("changes", "Example", "defined"),
        ("archive", "example", "complete"),
    ):
        folder = anyio.Path(tmp_path / ".specle" / location / name)
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps(
                {
                    "$schema": "specle://schemas/change-status/1.0",
                    "kind": "feature",
                    "status": state,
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
    monkeypatch.chdir(tmp_path)
    await main(["list"] + ([format_arg] if format_arg else []))
    output = capsys.readouterr().out
    assert "Example" in output and "invalid" in output and "reconcile" in output
    if format_arg == "--json":
        row = json.loads(output)["changes"][0]
        assert row["kind"] == "feature"
        assert row["status"] == "invalid"
        assert row["next_action"] == "reconcile"


@pytest.mark.anyio
async def test_reconcile_discovers_names_that_cannot_be_lowercased_to_valid_names(
    tmp_path: Path,
) -> None:
    from specle.reconcile import analyse, collisions

    for name in ("İ", "-invalid-"):
        await anyio.Path(tmp_path / ".specle" / "changes" / name).mkdir(parents=True)
    issues = await collisions(tmp_path)
    assert {item["copies"][0]["name"] for item in issues} == {"İ", "-invalid-"}
    for name in ("İ", "-invalid-"):
        report = await analyse(tmp_path, name)
        assert report["recommendation"] == "repair"


@pytest.mark.anyio
@pytest.mark.parametrize("location", ["changes", "archive"])
async def test_repair_invalid_name_with_explicit_replacement(
    tmp_path: Path, location: str
) -> None:
    from specle.reconcile import repair_name

    source = anyio.Path(tmp_path / ".specle" / location / "İ")
    await source.mkdir(parents=True)
    await (source / "story.md").write_text("Spec contents")
    await repair_name(tmp_path, "İ", "valid-name")
    assert (
        await (source.parent / "valid-name" / "story.md").read_text() == "Spec contents"
    )


@pytest.mark.anyio
async def test_cli_repairs_invalid_name_with_explicit_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = anyio.Path(tmp_path / ".specle" / "changes" / "İ")
    await folder.mkdir(parents=True)
    await (folder / "story.md").write_text("Record")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "İ", "--repair", "valid-name"])
    assert await (folder.parent / "valid-name" / "story.md").read_text() == "Record"
    assert "Repaired active name" in capsys.readouterr().out


@pytest.mark.anyio
async def test_name_repair_updates_references_in_invalid_named_spec(
    tmp_path: Path,
) -> None:
    from specle.reconcile import repair_name

    specs = anyio.Path(tmp_path / ".specle" / "changes")
    source = specs / "Example"
    other = specs / "-other-"
    await source.mkdir(parents=True)
    await other.mkdir()
    await (source / "status.json").write_text(
        json.dumps({"dependencies": [], "relationships": []})
    )
    await (other / "status.json").write_text(
        json.dumps({"dependencies": ["Example"], "relationships": []})
    )
    await repair_name(tmp_path, "Example")
    status = json.loads(await (other / "status.json").read_text())
    assert status["dependencies"] == ["example"]


@pytest.mark.anyio
async def test_validation_detects_case_insensitive_duplicates_with_invalid_names(
    tmp_path: Path,
) -> None:
    for location, name in (("changes", "-Invalid-"), ("archive", "-invalid-")):
        await anyio.Path(tmp_path / ".specle" / location / name).mkdir(parents=True)
    snapshot = await ChangeRecord.snapshot(tmp_path)
    assert (
        sum("invalid change directory name" in item for item in snapshot.diagnostics)
        == 2
    )
    assert any("duplicate change name" in item for item in snapshot.diagnostics)


@pytest.mark.anyio
async def test_listing_prioritizes_duplicate_over_invalid_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location in ("changes", "archive"):
        directory = anyio.Path(tmp_path / ".specle" / location / "Invalid")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "$schema": "specle://schemas/change-status/1.0",
                    "kind": "feature",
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
            )
        )
    monkeypatch.chdir(tmp_path)
    await main(["list", "--json"])
    row = json.loads(capsys.readouterr().out)["changes"][0]
    assert row["name"] == "Invalid"
    assert row["status"] == "duplicate"
    assert row["next_action"] == "reconcile"


@pytest.mark.anyio
async def test_rename_preserves_ambiguous_relationship_with_invalid_kind(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    parent = {
        "kind": "feature",
        "created_at": 1,
        "status": "planned",
        "relationships": [
            {"change": "fix-issue", "type": "bugfix", "delivery": "with-related-change"}
        ],
    }
    linked = {
        "kind": [],
        "relationships": [
            {"change": "example", "type": "origin", "delivery": "with-related-change"}
        ],
    }
    for location, name, data in (
        ("changes", "example", parent),
        (
            "archive",
            "example",
            {
                "kind": "feature",
                "created_at": 2,
                "status": "complete",
                "relationships": [],
            },
        ),
        ("changes", "fix-issue", linked),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(data))
    warnings = await rename_active(tmp_path, "example", "new-example")
    result = json.loads(await (root / "changes/fix-issue/status.json").read_text())
    assert result["kind"] == []
    assert result["relationships"][0]["change"] == "example"
    assert any("ambiguous relationship" in warning for warning in warnings)
    assert any("kind: []" in warning for warning in warnings)


@pytest.mark.anyio
async def test_rename_reports_invalid_source_kind_for_ambiguous_relationship(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    source = {
        "kind": [],
        "created_at": 1,
        "status": "planned",
        "relationships": [
            {"change": "fix-issue", "type": "bugfix", "delivery": "with-related-change"}
        ],
    }
    linked = {
        "kind": "bugfix",
        "relationships": [
            {"change": "example", "type": "origin", "delivery": "with-related-change"}
        ],
    }
    for location, name, data in (
        ("changes", "example", source),
        (
            "archive",
            "example",
            {
                "kind": "feature",
                "created_at": 2,
                "status": "complete",
                "relationships": [],
            },
        ),
        ("changes", "fix-issue", linked),
    ):
        folder = root / location / name
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(data))
    warnings = await rename_active(tmp_path, "example", "new-example")
    result = json.loads(await (root / "changes/fix-issue/status.json").read_text())
    assert result["relationships"][0]["change"] == "example"
    assert any(
        "ambiguous relationship" in warning and "kind: []" in warning
        for warning in warnings
    )


@pytest.mark.anyio
async def test_diagnose_displays_artifact_comparison_and_scores_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, state in (("changes", "planned"), ("archive", "complete")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": state})
        )
        await (directory / "identical.md").write_text("same\n")
    await (anyio.Path(tmp_path / ".specle/archive/example/story.md")).write_text(
        "one\ntwo\n"
    )
    await (anyio.Path(tmp_path / ".specle/changes/example/story.md")).write_text(
        "one\nthree\nfour\n"
    )
    await (anyio.Path(tmp_path / ".specle/changes/example/tasks.md")).write_text(
        "task\n"
    )
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example"])
    output = capsys.readouterr().out
    assert "Left: archive" in output and "Right: active" in output
    assert "identical.md" in output and "identical" in output
    assert "story.md" in output and "+2 -1" in output
    assert "tasks.md" in output and "missing left" in output
    assert "capabilities.md | missing both" in output


@pytest.mark.anyio
async def test_equal_scores_prefer_archive_when_evidence_does_not_conflict(
    tmp_path: Path,
) -> None:
    import os

    for location, content in (("changes", "a"), ("archive", "b")):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": "planned"})
        )
        await (directory / "note.txt").write_text(content)
        os.utime(str(directory / "note.txt"), (1000000000, 1000000000))
    result = await analyse(tmp_path, "example")
    assert result["recommendation"] == "keep-archive"


@pytest.mark.anyio
async def test_update_timestamp_alone_does_not_overrule_terminal_archive(
    tmp_path: Path,
) -> None:
    for location, state, updated in (
        ("changes", "planned", 50),
        ("archive", "complete", 10),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "created_at": 1,
                    "status": state,
                    "updated_at": updated,
                }
            )
        )
    assert (await analyse(tmp_path, "example"))["recommendation"] == "keep-archive"


@pytest.mark.anyio
async def test_new_review_revision_can_indicate_later_planned_generation(
    tmp_path: Path,
) -> None:
    base = {
        "sources": [{"id": "old-review"}],
        "items": [{"id": "old", "source_ids": ["old-review"], "decision": "accept"}],
    }
    updated = {
        "sources": [*base["sources"], {"id": "new-review"}],
        "items": [
            *base["items"],
            {
                "id": "new",
                "source_ids": ["new-review"],
                "decision": "vary",
                "dispatch": {
                    "workflow": "revise",
                    "execution": "in-place",
                    "state": "pending",
                },
            },
        ],
    }
    for location, state, record in (
        ("changes", "planned", updated),
        ("archive", "approved", base),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": state})
        )
        await (directory / "review-findings.json").write_text(json.dumps(record))
    assert (await analyse(tmp_path, "example"))["recommendation"] == "keep-active"


@pytest.mark.anyio
async def test_invalid_and_undecided_finding_counts_are_not_progress_evidence(
    tmp_path: Path,
) -> None:
    for location in ("changes", "archive"):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "created_at": 1, "status": "planned"})
        )
    await (
        anyio.Path(tmp_path / ".specle/changes/example/review-findings.json")
    ).write_text(json.dumps({"items": [{"id": "a", "decision": "bogus"}, {"id": "b"}]}))
    result = await analyse(tmp_path, "example")
    assert result["classification"] == "uncertain"


@pytest.mark.anyio
async def test_shared_decision_does_not_hide_side_only_undecided_finding(
    tmp_path: Path,
) -> None:
    shared = {"id": "shared", "decision": "accept"}
    for location, updated, items in (
        ("changes", 2, [shared, {"id": "new"}]),
        ("archive", 1, [shared]),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "created_at": 1,
                    "status": "planned",
                    "updated_at": updated,
                }
            )
        )
        await (directory / "review-findings.json").write_text(
            json.dumps({"items": items})
        )
    import os

    os.utime(
        str(tmp_path / ".specle/changes/example/review-findings.json"),
        (2000000000, 2000000000),
    )
    os.utime(
        str(tmp_path / ".specle/archive/example/review-findings.json"),
        (1000000000, 1000000000),
    )
    assert (await analyse(tmp_path, "example"))["classification"] == "uncertain"


@pytest.mark.anyio
async def test_corrupt_artifact_lowers_score_despite_weak_metadata(
    tmp_path: Path,
) -> None:
    import os

    for location, updated, payload, mtime in (
        ("changes", 2, "bad malformed data", 2_000_000_000),
        ("archive", 1, "{}", 1_000_000_000),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": "planned",
                    "created_at": 1,
                    "updated_at": updated,
                }
            )
        )
        await (directory / "evidence.json").write_text(payload)
        os.utime(str(directory / "evidence.json"), (mtime, mtime))
    result = await analyse(tmp_path, "example")
    assert result["recommendation"] == "keep-archive"
    assert any("malformed" in message for message in result["diagnostics"])


@pytest.mark.anyio
async def test_malformed_reference_is_inventory_not_reconciliation_evidence(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, completed in (("changes", 4), ("archive", 0)):
        directory = root / location / "example"
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps(
                {
                    "kind": "feature",
                    "status": "planned",
                    "created_at": 1,
                    "updated_at": 1,
                    "progress": {"tasks_completed": completed, "tasks_total": 4},
                }
            )
        )
    reference = root / "changes/example/references/background.json"
    await reference.parent.mkdir()
    await reference.write_text("{")

    result = await analyse(tmp_path, "example")

    assert result["recommendation"] == "keep-active"
    assert "references/background.json" in result["artifacts"]["active_only"]
    assert not any(
        "references/background.json" in message for message in result["diagnostics"]
    )
    comparison = {
        entry["artifact"]: entry["outcome"]
        for entry in result["comparison"]["artifacts"]
    }
    assert comparison["references/background.json"] == "missing right (1 bytes)"

    archive_reference = root / "archive/example/references/background.json"
    await archive_reference.parent.mkdir()
    await archive_reference.write_bytes(b"\xff\x00")

    result = await analyse(tmp_path, "example")
    comparison = {
        entry["artifact"]: entry["outcome"]
        for entry in result["comparison"]["artifacts"]
    }
    assert comparison["references/background.json"] == "left 1 bytes / right 2 bytes"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "contents",
    ['{"kind":"feature","status":"planned","dependencies":["eXample"]}', "{"],
)
async def test_automatic_archive_repair_defers_uninspectable_references(
    tmp_path: Path, contents: str
) -> None:
    from specle.reconcile import repair_archive_names

    archived = anyio.Path(tmp_path / ".specle/archive/Example")
    parent = anyio.Path(tmp_path / ".specle/changes/parent")
    await archived.mkdir(parents=True)
    await parent.mkdir(parents=True)
    await (archived / "status.json").write_text(
        '{"kind":"feature","status":"complete"}'
    )
    await (parent / "status.json").write_text(contents)
    messages = await repair_archive_names(tmp_path)
    assert any("defer" in message.lower() for message in messages)
    assert (
        await (archived / "status.json").read_text()
        == '{"kind":"feature","status":"complete"}'
    )
    assert await (parent / "status.json").read_text() == contents


@pytest.mark.anyio
@pytest.mark.parametrize(
    "unusable",
    [
        {},
        {"kind": "feature"},
        {"status": "planned"},
        {"kind": "unknown", "status": "planned"},
        {"kind": "feature", "status": "unknown"},
    ],
)
async def test_status_repair_requires_usable_kind_and_status(
    tmp_path: Path, unusable: dict
) -> None:
    for location, content in (("changes", "{"), ("archive", json.dumps(unusable))):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(content)
    with pytest.raises(ReconcileError, match="usable"):
        await repair_status(tmp_path, "example")
    assert (
        await (anyio.Path(tmp_path / ".specle/changes/example/status.json")).read_text()
        == "{"
    )


@pytest.mark.anyio
async def test_status_repair_accepts_partial_valid_source_and_repairs_incomplete_target(
    tmp_path: Path,
) -> None:
    for location, data in (
        ("changes", {}),
        ("archive", {"kind": "feature", "status": "planned"}),
    ):
        directory = anyio.Path(tmp_path / ".specle" / location / "example")
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(json.dumps(data))
    assert await repair_status(tmp_path, "example") == "archive"
    assert json.loads(
        await (anyio.Path(tmp_path / ".specle/changes/example/status.json")).read_text()
    ) == {"kind": "feature", "status": "planned"}


@pytest.mark.anyio
async def test_cli_repairs_incomplete_valid_json_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for location, data in (
        ("changes", {}),
        ("archive", {"kind": "feature", "status": "complete"}),
    ):
        folder = anyio.Path(tmp_path / ".specle" / location / "example")
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(json.dumps(data))
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "example", "--repair"])
    assert '"outcome": "status-repaired"' in capsys.readouterr().out
    assert (
        json.loads(
            await (
                anyio.Path(tmp_path / ".specle/changes/example/status.json")
            ).read_text()
        )["status"]
        == "complete"
    )


@pytest.mark.anyio
async def test_keep_archive_defers_automatic_survivor_rename_with_unreadable_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location, state in (("changes", "planned"), ("archive", "complete")):
        directory = root / location / "Example"
        await directory.mkdir(parents=True)
        await (directory / "status.json").write_text(
            json.dumps({"kind": "feature", "status": state, "created_at": 1})
        )
    other = root / "changes" / "other"
    await other.mkdir()
    await (other / "status.json").write_text("{")
    monkeypatch.chdir(tmp_path)
    await main(["reconcile", "diagnose", "Example", "--keep-archive"])
    assert "deferred" in capsys.readouterr().out.lower()
    assert (
        json.loads(await (root / "archive/Example/status.json").read_text())["status"]
        == "complete"
    )
    assert await (other / "status.json").read_text() == "{"


@pytest.mark.anyio
async def test_review_decision_outweighs_individual_planning_artifacts(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path / ".specle")
    for location in ("changes", "archive"):
        folder = root / location / "example"
        await folder.mkdir(parents=True)
        await (folder / "status.json").write_text(
            json.dumps({"kind": "feature", "status": "planned", "created_at": 1})
        )
    await (root / "changes/example/review-findings.json").write_text(
        json.dumps({"items": [{"id": "finding", "decision": "accept"}]})
    )
    await (root / "archive/example/design.md").write_text("design")
    await (root / "archive/example/estimate.md").write_text("M")
    result = await analyse(tmp_path, "example")
    assert result["comparison"]["left"] == "active"
