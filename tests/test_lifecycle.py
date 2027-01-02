import json
from pathlib import Path

import anyio
import pytest

from specle.change_record import ChangeRecord
from specle.change_state import read_change_state, resolve_change
from specle.inventory import (
    LifecycleDeclaration,
    LifecycleState,
    LifecycleTransition,
    SkillMetadata,
    analyse_lifecycle,
    scan_managed_inventory,
)
from specle.lifecycle import Lifecycle, validate_runtime_records
from specle.paths import ArtifactName
from specle.schema_registry import SCHEMA_IDENTIFIERS
from specle.state_enums import ManagedSkill, ReviewReadiness


async def next_lifecycle_action(
    record: ChangeRecord,
    selected_name: str | None,
    skills: tuple[SkillMetadata, ...] | None = None,
) -> str | None:
    await set_selection(record.root, selected_name)
    lifecycle = (
        Lifecycle(skills, record.root)
        if skills is not None
        else await Lifecycle.load(record.root)
    )
    return await lifecycle.next_action(record)


async def set_selection(
    root: Path, selected: str | None, *, sidecar: bool = False
) -> None:
    directory = anyio.Path(root) / ".specle"
    await directory.mkdir(parents=True, exist_ok=True)
    selector = directory / ("current-sidecars" if sidecar else "current-change")
    if selected is None:
        await selector.unlink(missing_ok=True)
    else:
        await selector.write_text(selected + "\n")


async def _record(
    name: str, directory: Path, status: dict[str, object], archived: bool
) -> ChangeRecord:
    path = anyio.Path(directory)
    await path.mkdir(parents=True, exist_ok=True)
    contents = {
        "$schema": SCHEMA_IDENTIFIERS["change-status"],
        "created_at": 1,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
        **status,
    }
    await (path / "status.json").write_text(json.dumps(contents))
    return ChangeRecord(name, directory, archived, root=directory)


@pytest.mark.anyio
@pytest.mark.parametrize("archived", [False, True])
@pytest.mark.parametrize(
    ("states", "expected"),
    [
        (["complete"], ReviewReadiness.NONE),
        (["completed"], ReviewReadiness.NONE),
        (["complete", "completed"], ReviewReadiness.NONE),
        (["completed", "pending"], ReviewReadiness.BLOCKED),
        (["failed"], ReviewReadiness.BLOCKED),
        (["unknown"], ReviewReadiness.BLOCKED),
        ([{"bad": "state"}], ReviewReadiness.BLOCKED),
    ],
)
async def test_review_dispatch_readiness_accepts_both_completed_spellings(
    tmp_path: Path, archived: bool, states: list[object], expected: ReviewReadiness
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "approved"},
        archived,
    )
    items = [
        {
            "decision": "accept" if i % 2 == 0 else "vary",
            "route": "revise",
            "dispatch": {"state": state},
        }
        for i, state in enumerate(states)
    ]
    findings = anyio.Path(record.directory) / "review-findings.json"
    original = json.dumps({"items": items})
    await findings.write_text(original)
    assert await record.review_readiness() == expected
    assert await record.review_readiness() == expected
    assert await findings.read_text() == original


@pytest.mark.anyio
@pytest.mark.parametrize("unfinished", [True, False])
async def test_pending_review_checks_local_findings_in_same_scope(
    tmp_path: Path, unfinished: bool
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "committed"},
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "source_ids": ["review"],
                        "decision": "decline",
                        "review_actions": {"response": "pending"},
                    },
                    {
                        "source_ids": ["review"],
                        "decision": "accept",
                        "route": "revise",
                        "dispatch": {"state": "pending" if unfinished else "complete"},
                    },
                ]
            }
        )
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
async def test_multiple_deferred_findings_can_be_reconciled(tmp_path: Path) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "committed"},
        False,
    )
    item = {
        "decision": "accept",
        "route": "define",
        "dispatch": {"state": "pending"},
        "review_actions": {"response": "pending"},
    }
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps({"items": [item, item]})
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
async def test_packaged_lifecycle_has_no_graph_diagnostics() -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    assert (await scan_managed_inventory(root.parent)).lifecycle.diagnostics == ()


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "docs", "release"])
@pytest.mark.parametrize(
    ("status", "response", "expected"),
    [
        ("approved", "pending", "resolve"),
        ("committed", "pending", "resolve"),
        ("approved", "complete", "commit"),
        ("committed", "complete", "complete"),
        ("verified", "pending", "review"),
    ],
)
async def test_pending_review_actions_route_after_follow_up(
    tmp_path: Path, status: str, response: str, expected: str, kind: str
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": kind, "status": status}, False
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps({"items": [{"review_actions": {"response": response}}]})
    )
    assert await next_lifecycle_action(record, "example") == expected


@pytest.mark.anyio
async def test_pending_thread_decision_routes_to_resolve(tmp_path: Path) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "committed"},
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps(
            {"items": [{"review_actions": {"resolution": "user-decision-pending"}}]}
        )
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
async def test_approved_pr_followup_routes_to_commit_before_response(
    tmp_path: Path,
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {
            "kind": "feature",
            "status": "approved",
            "delivery": {"reference": "https://example.invalid/pr/1"},
        },
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps({"items": [{"review_actions": {"response": "pending"}}]})
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("sidecar_status", "ready"), [("building", False), ("complete", True)]
)
async def test_pending_review_waits_for_executed_sidecar(
    tmp_path: Path, sidecar_status: str, ready: bool
) -> None:
    parent_dir = tmp_path / ".specle" / "changes" / "parent"
    sidecar_dir = (
        tmp_path
        / ".specle"
        / ("archive" if sidecar_status == "complete" else "changes")
        / "repair"
    )
    await _record(
        "parent", parent_dir, {"kind": "feature", "status": "committed"}, False
    )
    await _record(
        "repair",
        sidecar_dir,
        {"kind": "bugfix", "status": sidecar_status},
        sidecar_status == "complete",
    )
    parent = ChangeRecord("parent", parent_dir, False, root=tmp_path)
    await (anyio.Path(parent_dir) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "decision": "accept",
                        "review_actions": {"response": "pending"},
                        "dispatch": {
                            "state": "complete",
                            "execution": "execute",
                            "resulting_spec": "repair",
                        },
                    }
                ]
            }
        )
    )
    assert await next_lifecycle_action(parent, "parent") == "resolve"


@pytest.mark.anyio
async def test_incomplete_dispatch_without_review_reply_routes_to_resolve(
    tmp_path: Path,
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "approved"},
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "decision": "accept",
                        "route": "revise",
                        "dispatch": {"state": "pending"},
                    }
                ]
            }
        )
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
@pytest.mark.parametrize("model", ["request", "local"])
@pytest.mark.parametrize("mismatch", ["none", "commit", "relationship"])
async def test_jointly_committed_sidecar_allows_review_reconciliation(
    tmp_path: Path,
    model: str,
    mismatch: str,
) -> None:
    delivery = {
        "commit": "abc",
        **(
            {
                "reference": "https://example.invalid/pr/1",
                "head_branch": "feature/parent",
                "target_branch": "main",
            }
            if model == "request"
            else {"branch": "feature/parent"}
        ),
    }
    parent_dir = tmp_path / ".specle" / "changes" / "parent"
    await _record(
        "parent",
        parent_dir,
        {
            "kind": "feature",
            "status": "committed",
            "delivery": delivery,
            "relationships": [
                {
                    "change": "repair",
                    "type": "bugfix",
                    "delivery": "with-related-change",
                }
            ],
        },
        False,
    )
    await _record(
        "repair",
        tmp_path / ".specle" / "changes" / "repair",
        {
            "kind": "bugfix",
            "status": "committed",
            "delivery": {**delivery, "commit": "different"}
            if mismatch == "commit"
            else delivery,
            "relationships": []
            if mismatch == "relationship"
            else [
                {
                    "change": "parent",
                    "type": "origin",
                    "delivery": "with-related-change",
                }
            ],
        },
        False,
    )
    parent = ChangeRecord("parent", parent_dir, False, root=tmp_path)
    await (anyio.Path(parent_dir) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "decision": "accept",
                        "review_actions": {"response": "pending"},
                        "dispatch": {
                            "state": "complete",
                            "execution": "execute",
                            "resulting_spec": "repair",
                        },
                    }
                ]
            }
        )
    )
    assert await next_lifecycle_action(parent, "parent") == "resolve"


@pytest.mark.anyio
async def test_eligible_deferred_define_routes_to_resolve(tmp_path: Path) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "committed"},
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "decision": "accept",
                        "route": "revise",
                        "dispatch": {"state": "complete"},
                        "review_actions": {"response": "pending"},
                    },
                    {
                        "decision": "accept",
                        "route": "define",
                        "dispatch": {"state": "pending"},
                        "review_actions": {"response": "pending"},
                    },
                ]
            }
        )
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
async def test_deferred_define_waits_for_other_unfinished_followup(
    tmp_path: Path,
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "committed"},
        False,
    )
    await (anyio.Path(record.directory) / "review-findings.json").write_text(
        json.dumps(
            {
                "items": [
                    {
                        "decision": "accept",
                        "route": "revise",
                        "dispatch": {"state": "pending"},
                        "review_actions": {"response": "pending"},
                    },
                    {
                        "decision": "accept",
                        "route": "define",
                        "dispatch": {"state": "pending"},
                        "review_actions": {"response": "pending"},
                    },
                ]
            }
        )
    )
    assert await next_lifecycle_action(record, "example") == "resolve"


@pytest.mark.anyio
async def test_next_lifecycle_action_uses_kind_and_selection_context(
    tmp_path: Path,
) -> None:
    planned_change = await _record(
        "normal",
        tmp_path / "normal",
        {"kind": "feature", "status": "planned"},
        False,
    )
    planned_bugfix = await _record(
        "repair",
        tmp_path / "repair",
        {"kind": "bugfix", "status": "planned"},
        False,
    )

    assert await next_lifecycle_action(planned_change, None) == "activate"
    assert await next_lifecycle_action(planned_change, "normal") == "estimate"
    assert await next_lifecycle_action(planned_bugfix, None) == "activate"


@pytest.mark.anyio
async def test_next_action_uses_lifecycle_metadata(tmp_path: Path) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "verified"},
        False,
    )
    declaration = LifecycleDeclaration(
        accepts=("building",),
        creates=(),
        terminal=(),
        transitions=(
            LifecycleTransition(
                LifecycleState("building"),
                LifecycleState("verified"),
                ManagedSkill.TRIAGE,
            ),
        ),
    )
    skill = SkillMetadata(
        name="verify",
        specle_group="Quality",
        description="",
        usage="",
        requires=(),
        path=Path("verify"),
        lifecycle=declaration,
    )
    assert (
        await next_lifecycle_action(record, "example", (skill,)) == ManagedSkill.TRIAGE
    )


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["bugfix", "refactor"])
async def test_abbreviated_next_action_uses_task_completion(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "building"}, False
    )
    assert await next_lifecycle_action(record, None) == "build"
    (tmp_path / "tasks.md").write_text("# Tasks\n")
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "building"}, False
    )
    assert await next_lifecycle_action(record, None) == "build"
    (tmp_path / "tasks.md").write_text("```markdown\n- [x] Example\n```\n")
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "building"}, False
    )
    assert await next_lifecycle_action(record, None) == "build"
    (tmp_path / "tasks.md").write_text("- [x] Done\n- [ ] Remaining\n")
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "building"}, False
    )
    assert await next_lifecycle_action(record, None) == "build"
    (tmp_path / "tasks.md").write_text("- [x] Done\n")
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "building"}, False
    )
    assert await next_lifecycle_action(record, None) == "verify"


@pytest.mark.anyio
async def test_defined_spike_next_action_depends_on_selection(tmp_path: Path) -> None:
    spike = await _record(
        "investigate",
        tmp_path / "investigate",
        {"kind": "spike", "status": "defined"},
        False,
    )
    assert await next_lifecycle_action(spike, None) == "activate"
    assert await next_lifecycle_action(spike, "investigate") == "activate"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status,action", [("spiking", "complete"), ("committed", "complete")]
)
async def test_spike_delivery_state_is_valid_and_reports_next_action(
    tmp_path: Path, status: str, action: str
) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "investigate",
        status=status,
        kind="spike",
        review_status="not-applicable",
    )
    status_file = target / ".specle" / "changes" / "investigate" / "status.json"
    record = json.loads(await anyio.Path(status_file).read_text())
    record["verification"] = {"status": "not-applicable"}
    if status == "committed":
        record["delivery"] = {"branch": "feature/investigate", "commit": "abc123"}
    await anyio.Path(status_file).write_text(json.dumps(record))
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    skills = tuple(skill.metadata for skill in inventory.skills)
    assert await validate_runtime_records(target, skills) == ()
    assert (
        await next_lifecycle_action(
            await _record("investigate", status_file.parent, record, False),
            "investigate",
        )
        == action
    )


@pytest.mark.anyio
async def test_paused_spike_reports_activate_and_validates(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "investigate",
        status="paused",
        kind="spike",
        review_status="not-applicable",
    )
    status_file = anyio.Path(
        target / ".specle" / "changes" / "investigate" / "status.json"
    )
    record = json.loads(await status_file.read_text())
    record.update(
        paused_at=3,
        resumed_at=2,
        spike_activity=[
            {"started_at": 1, "stopped_at": 3, "branch": "spike/investigate/wip"}
        ],
    )
    await status_file.write_text(json.dumps(record))
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    assert (
        await next_lifecycle_action(
            await _record("investigate", Path(str(status_file.parent)), record, False),
            None,
        )
        == "activate"
    )


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "release"])
async def test_pause_marker_preserves_normal_status_and_routes_activate(
    tmp_path: Path,
    kind: str,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="building", kind=kind)
    directory = target / ".specle" / "changes" / "example"
    marker = {
        "$schema": SCHEMA_IDENTIFIERS["pause-marker"],
        "spec": "example",
        "suspended": True,
        "lifecycle_status": "building",
        "sidecars": [],
        "worktree": "/project",
        "branch": "main",
        "pause_base": "abc123",
        "head": "abc123",
        "phase": "stashed",
        "stash_ref": None,
    }
    (directory / ".paused.json").write_text(json.dumps(marker))

    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    snapshot = await read_change_state(target)
    record = await resolve_change(snapshot, "example")
    assert ((await record.status())[0] or {})["status"] == "building"
    assert await next_lifecycle_action(record, None) == "activate"


@pytest.mark.anyio
async def test_completed_change_can_enter_triage_followup() -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    skills = tuple(
        record.metadata for record in (await scan_managed_inventory(root)).skills
    )
    triage = next(skill for skill in skills if skill.name == "triage")
    assert triage.lifecycle is not None
    followups = {
        (edge.target.status, edge.next_skill)
        for edge in triage.lifecycle.transitions
        if edge.source.status == "complete"
    }
    assert ("triaged", "resolve") in followups
    assert analyse_lifecycle(skills).diagnostics == ()


@pytest.mark.anyio
@pytest.mark.parametrize("selected", [None, "example"])
async def test_pending_pr_completion_is_available_without_selection(
    tmp_path: Path, selected: str | None
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="complete")
    status_path = anyio.Path(target / ".specle" / "changes" / "example" / "status.json")
    status = json.loads(await status_path.read_text())
    status["delivery"] = {
        "reference": "https://example.invalid/project/pull/1",
        "head_branch": "feature/example",
        "target_branch": "main",
        "commit": "abc1234",
        "event": "pull-request-created",
    }
    await status_path.write_text(json.dumps(status))
    record = await resolve_change(await read_change_state(target), "example")

    assert await next_lifecycle_action(record, selected) == "complete"
    await (anyio.Path(record.directory) / ".completed.json").write_text("{}")
    assert await next_lifecycle_action(record, selected) == "sync"


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "docs", "release", "bugfix", "refactor"])
@pytest.mark.parametrize("status", ["complete", "cancelled"])
async def test_unarchived_terminal_changes_and_sidecars_route_to_sync(
    tmp_path: Path, kind: str, status: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status=status, kind=kind)
    snapshot = await read_change_state(target)
    record = await resolve_change(snapshot, "example")

    assert await next_lifecycle_action(record, None) == (
        "sync" if status == "cancelled" else "complete"
    )
    if status == "complete":
        await (anyio.Path(record.directory) / ".completed.json").write_text("{}")
        assert await next_lifecycle_action(record, None) == "sync"


@pytest.mark.anyio
@pytest.mark.parametrize("status", ["complete", "cancelled"])
async def test_active_paused_change_resumes_its_recorded_terminal_status(
    tmp_path: Path, status: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status=status)
    directory = target / ".specle" / "changes" / "example"
    (directory / ".paused.json").write_text(
        json.dumps(
            {
                "$schema": SCHEMA_IDENTIFIERS["pause-marker"],
                "spec": "example",
                "suspended": True,
                "lifecycle_status": status,
                "sidecars": [],
                "worktree": "/project",
                "branch": "main",
                "pause_base": "abc123",
                "head": "abc123",
                "phase": "ready",
                "stash_ref": None,
            }
        )
    )
    snapshot = await read_change_state(target)
    record = await resolve_change(snapshot, "example")
    assert ((await record.status())[0] or {})["status"] == status
    assert await next_lifecycle_action(record, None) == "activate"
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    (directory / ".paused.json").unlink()
    snapshot = await read_change_state(target)
    restored = await resolve_change(snapshot, "example")
    assert ((await restored.status())[0] or {})["status"] == status
    assert await next_lifecycle_action(restored, "example") == (
        "sync" if status == "cancelled" else "complete"
    )
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["bugfix", "docs"])
@pytest.mark.parametrize("parent_kind", ["feature", "release"])
async def test_paused_sidecar_is_discoverable_from_its_own_marker(
    tmp_path: Path,
    kind: str,
    parent_kind: str,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "parent", status="building", kind=parent_kind)
    _write_status(target, "repair", status="building", kind=kind)
    parent = target / ".specle" / "changes" / "parent"
    sidecar = target / ".specle" / "changes" / "repair"
    status = json.loads((sidecar / "status.json").read_text())
    status["first_build_at"] = 1
    (sidecar / "status.json").unlink()
    common = {
        "$schema": SCHEMA_IDENTIFIERS["pause-marker"],
        "suspended": True,
        "lifecycle_status": "building",
        "worktree": "/project",
        "branch": "main",
        "pause_base": "abc123",
        "head": "abc123",
        "phase": "ready",
    }
    (parent / ".paused.json").write_text(
        json.dumps(
            {**common, "spec": "parent", "sidecars": ["repair"], "stash_ref": None}
        )
    )
    (sidecar / ".paused.json").write_text(
        json.dumps(
            {
                **common,
                "spec": "repair",
                "change": "parent",
                "stash_ref": None,
                "saved_status": status,
                "restart_spec": "# Repair the defect\n",
                **(
                    {"restart_requirements": "# Documentation requirements\n"}
                    if kind == "docs"
                    else {}
                ),
            }
        )
    )
    snapshot = await read_change_state(target)
    record = await resolve_change(snapshot, "repair")
    assert (await record.status())[0] == status
    assert (
        await record.artifact(ArtifactName.STORY)
    ).content == "# Repair the defect\n"
    assert (
        await record.artifact(ArtifactName.STORY)
    ).content == "# Repair the defect\n"
    if kind == "docs":
        assert (
            await record.artifact(ArtifactName.REQUIREMENTS)
        ).content == "# Documentation requirements\n"
    assert await next_lifecycle_action(record, None) == "activate"
    assert not (sidecar / "status.json").exists()
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )

    fresh = {**status, "status": "defined", "activated_at": None}
    fresh.pop("first_build_at")
    parent_status = json.loads((parent / "status.json").read_text())
    parent_status["relationships"] = [
        {"change": "repair", "type": kind, "delivery": "with-related-change"}
    ]
    (parent / "status.json").write_text(json.dumps(parent_status))
    (sidecar / "status.json").write_text(json.dumps(fresh))
    (sidecar / "story.md").write_text("# Repair the defect\n")
    (parent / ".paused.json").write_text(
        json.dumps(
            {
                **common,
                "spec": "parent",
                "sidecars": [],
                "detached_sidecars": ["repair"],
                "stash_ref": None,
            }
        )
    )
    (sidecar / ".paused.json").unlink()
    snapshot = await read_change_state(target)
    fresh_record = await resolve_change(snapshot, "repair")
    parent_record = await resolve_change(snapshot, "parent")
    assert (await fresh_record.status())[0] == fresh
    assert await next_lifecycle_action(fresh_record, None) == "activate"
    assert await next_lifecycle_action(parent_record, None) == "activate"
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("kind", "next_action"),
    [("bugfix", "sync"), ("refactor", "sync"), ("spike", "cancel")],
)
async def test_interrupted_cancellation_is_valid_and_retryable(
    tmp_path: Path, kind: str, next_action: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="cancelled", kind=kind)
    snapshot = await read_change_state(target)
    record = await resolve_change(snapshot, "example")
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    assert await next_lifecycle_action(record, None) == next_action


@pytest.mark.anyio
async def test_active_change_keeps_historical_link_to_cancelled_sidecar(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "parent",
        status="defined",
        relationships=[
            {"change": "repair", "type": "bugfix", "delivery": "with-related-change"}
        ],
    )
    _write_status(target, "repair", status="cancelled", archived=True, kind="bugfix")
    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_active_sidecar_keeps_historical_link_to_cancelled_change(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "parent", status="cancelled", archived=True)
    _write_status(
        target,
        "repair",
        status="defined",
        kind="bugfix",
        relationships=[
            {"change": "parent", "type": "origin", "delivery": "with-related-change"}
        ],
    )
    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_parent_owned_pause_marker_accepts_started_sidecar_without_relationship(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "parent", status="building")
    _write_status(target, "repair", status="building", kind="bugfix")
    _write_status(target, "followup", status="building", kind="refactor")
    parent = target / ".specle" / "changes" / "parent"
    repair = target / ".specle" / "changes" / "repair"
    followup = target / ".specle" / "changes" / "followup"
    marker = {
        "$schema": SCHEMA_IDENTIFIERS["pause-marker"],
        "suspended": True,
        "lifecycle_status": "building",
        "sidecars": ["repair", "followup"],
        "worktree": "/project",
        "branch": "main",
        "pause_base": "abc123",
        "head": "abc123",
        "phase": "stashed",
        "stash_ref": None,
    }
    (parent / ".paused.json").write_text(json.dumps({**marker, "spec": "parent"}))

    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    diagnostics = await validate_runtime_records(
        target, tuple(skill.metadata for skill in inventory.skills)
    )
    assert any(item.code == "invalid-pause-marker" for item in diagnostics)

    sidecar_marker = {key: value for key, value in marker.items() if key != "sidecars"}
    repair_status = json.loads((repair / "status.json").read_text())
    repair_status["first_build_at"] = 1
    (repair / "status.json").write_text(json.dumps(repair_status))
    followup_status = json.loads((followup / "status.json").read_text())
    followup_status["first_build_at"] = 1
    (followup / "status.json").write_text(json.dumps(followup_status))
    (repair / ".paused.json").write_text(
        json.dumps(
            {
                **sidecar_marker,
                "spec": "repair",
                "change": "parent",
                "stash_ref": None,
                "saved_status": repair_status,
                "restart_spec": "# Repair\n",
            }
        )
    )
    (followup / ".paused.json").write_text(
        json.dumps(
            {
                **sidecar_marker,
                "spec": "followup",
                "change": "parent",
                "stash_ref": None,
                "saved_status": followup_status,
                "restart_spec": "# Followup\n",
            }
        )
    )
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    (repair / ".paused.json").unlink()
    (parent / ".paused.json").write_text(
        json.dumps({**marker, "spec": "parent", "sidecars": ["followup"]})
    )
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    (repair / ".paused.json").write_text(
        json.dumps(
            {
                **sidecar_marker,
                "spec": "repair",
                "change": "parent",
                "stash_ref": None,
                "saved_status": repair_status,
                "restart_spec": "# Repair\n",
            }
        )
    )
    diagnostics = await validate_runtime_records(
        target, tuple(skill.metadata for skill in inventory.skills)
    )
    assert any(item.code == "invalid-pause-marker" for item in diagnostics)


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "bugfix", "refactor"])
async def test_paused_status_is_reserved_for_spikes(tmp_path: Path, kind: str) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="paused", kind=kind)
    directory = target / ".specle" / "changes" / "example"
    record = json.loads(await (anyio.Path(directory) / "status.json").read_text())
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    diagnostics = await validate_runtime_records(
        target, tuple(skill.metadata for skill in inventory.skills)
    )
    assert any(item.code == "invalid-status" for item in diagnostics)
    assert (
        await next_lifecycle_action(
            await _record("example", directory, record, False), "example"
        )
        is None
    )


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["unknown-kind"])
async def test_unsupported_kind_does_not_offer_activation(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": kind, "status": "defined"}, False
    )
    assert await next_lifecycle_action(record, None) is None


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["release"])
async def test_selected_change_kinds_follow_lifecycle(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": kind, "status": "defined"}, False
    )
    assert await next_lifecycle_action(record, None) == "activate"
    assert await next_lifecycle_action(record, "example") == "build"


@pytest.mark.anyio
async def test_docs_sidecar_activation_preserves_parent_selection(
    tmp_path: Path,
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": "docs", "status": "planned"}, False
    )
    await set_selection(record.root, "parent")
    lifecycle = await Lifecycle.load(record.root)
    assert await lifecycle.next_action(record) == "activate"
    await set_selection(record.root, "example", sidecar=True)
    assert await lifecycle.next_action(record) == "build"
    assert (
        await (anyio.Path(record.root) / ".specle/current-change").read_text()
    ).strip() == "parent"


@pytest.mark.anyio
@pytest.mark.parametrize("parent_kind", ["feature", "release"])
async def test_docs_sidecar_is_reported_with_selected_parent(
    tmp_path: Path, parent_kind: str
) -> None:
    from specle.change_state import read_active_sidecars_in_order

    target = tmp_path / "project"
    _write_status(target, "parent", status="building", kind=parent_kind)
    _write_status(target, "writing", status="building", kind="docs")
    await set_selection(target, "parent")
    await set_selection(target, "writing", sidecar=True)
    snapshot = await read_change_state(target)
    present, names, diagnostics = await read_active_sidecars_in_order(target, snapshot)
    assert present and names == ("writing",) and diagnostics == ()


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["docs", "bugfix"])
async def test_standalone_sidecar_pause_routes_to_activation(
    tmp_path: Path, kind: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "writing", status="building", kind=kind)
    directory = anyio.Path(target / ".specle/changes/writing")
    saved_status = json.loads(await (directory / "status.json").read_text())
    await (directory / "status.json").unlink()
    await (directory / ".paused.json").write_text(
        json.dumps(
            {
                "$schema": SCHEMA_IDENTIFIERS["pause-marker"],
                "spec": "writing",
                "suspended": True,
                "lifecycle_status": "building",
                "worktree": str(target),
                "branch": "main",
                "pause_base": "abc",
                "head": "abc",
                "phase": "ready",
                "stash_ref": None,
                "saved_status": saved_status,
            }
        )
    )
    blueprint = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(blueprint)
    assert (
        await validate_runtime_records(
            target, tuple(skill.metadata for skill in inventory.skills)
        )
        == ()
    )
    record = await resolve_change(await read_change_state(target), "writing")
    assert await next_lifecycle_action(record, None) == "activate"


@pytest.mark.parametrize("parent_kind", ["feature", "release"])
def test_docs_sidecar_reciprocal_delivery_relationship(parent_kind: str) -> None:
    from specle.lifecycle import reciprocal_relationship

    parent: dict[str, object] = {
        "kind": parent_kind,
        "relationships": [
            {"change": "writing", "type": "docs", "delivery": "with-related-change"}
        ],
    }
    docs: dict[str, object] = {
        "kind": "docs",
        "relationships": [
            {"change": "parent", "type": "origin", "delivery": "with-related-change"}
        ],
    }
    assert reciprocal_relationship(parent, "parent", docs, "writing")


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "tooling", "chore", "docs", "release"])
async def test_completed_selected_kinds_route_to_sync(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": kind, "status": "complete"}, False
    )
    await (anyio.Path(record.directory) / ".completed.json").write_text("{}")
    assert await next_lifecycle_action(record, "example") == "sync"


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "tooling", "chore", "docs", "release"])
@pytest.mark.parametrize(
    ("status", "expected"),
    [("verified", "review"), ("approved", "commit"), ("committed", "complete")],
)
async def test_selected_kinds_continue_delivery(
    tmp_path: Path, kind: str, status: str, expected: str
) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": kind, "status": status}, False
    )
    assert await next_lifecycle_action(record, "example") == expected


@pytest.mark.anyio
async def test_docs_work_without_a_task_plan_remains_buildable(tmp_path: Path) -> None:
    record = await _record(
        "example", tmp_path / "example", {"kind": "docs", "status": "building"}, False
    )
    await set_selection(record.root, "parent")
    await set_selection(record.root, "example", sidecar=True)
    assert await (await Lifecycle.load(record.root)).next_action(record) == "build"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("verification", "expected"),
    [
        ("pass", "verify"),
        ("passed", "verify"),
        ("fail", "build"),
        ("failed", "build"),
        ("stale", "build"),
    ],
)
async def test_docs_review_handoff_without_task_plan(
    tmp_path: Path, verification: str, expected: str
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {
            "kind": "docs",
            "status": "building",
            "review": {"status": "resolved"},
            "verification": {"status": verification},
        },
        False,
    )
    assert await next_lifecycle_action(record, "example") == expected


@pytest.mark.anyio
@pytest.mark.parametrize("verification", ["fail", "failed"])
async def test_failed_verification_blocks_docs_handoff_even_if_build_complete(
    tmp_path: Path, verification: str
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {
            "kind": "docs",
            "status": "building",
            "progress": {"build_complete": True},
            "verification": {"status": verification},
        },
        False,
    )
    assert await next_lifecycle_action(record, "example") == "build"


@pytest.mark.anyio
@pytest.mark.parametrize("value", ["pass", "passed"])
async def test_verified_and_approved_accept_both_success_spellings(
    tmp_path: Path, value: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "verified", status="verified")
    file = target / ".specle/changes/verified/status.json"
    status = json.loads(file.read_text())
    status["verification"]["status"] = value
    file.write_text(json.dumps(status))
    _write_status(target, "approved", status="approved", review_status=value)
    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
@pytest.mark.parametrize("value", ["fail", "failed"])
async def test_failed_results_do_not_validate_as_success(
    tmp_path: Path, value: str
) -> None:
    target = tmp_path / "project"
    _write_status(target, "verified", status="verified")
    file = target / ".specle/changes/verified/status.json"
    status = json.loads(file.read_text())
    status["verification"]["status"] = value
    file.write_text(json.dumps(status))
    _write_status(target, "approved", status="approved", review_status=value)
    diagnostics = await validate_runtime_records(target, _runtime_skills())
    assert len([item for item in diagnostics if item.code == "missing-evidence"]) == 2


@pytest.mark.anyio
async def test_docs_completed_build_resumes_verification_without_tasks(
    tmp_path: Path,
) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "docs", "status": "building", "progress": {"build_complete": True}},
        False,
    )
    assert await next_lifecycle_action(record, "example") == "verify"


@pytest.mark.anyio
async def test_selected_spike_reports_active_sidecar_conflict(tmp_path: Path) -> None:
    from specle.change_state import read_active_sidecars_in_order

    target = tmp_path / "project"
    _write_status(target, "explore", status="spiking", kind="spike")
    _write_status(target, "writing", status="building", kind="docs")
    await set_selection(target, "explore")
    await set_selection(target, "writing", sidecar=True)
    snapshot = await read_change_state(target)
    _, names, diagnostics = await read_active_sidecars_in_order(target, snapshot)
    assert names == ("writing",)
    assert "active sidecars cannot coexist with a selected spike" in diagnostics


@pytest.mark.anyio
async def test_completed_release_tasks_route_to_verification(tmp_path: Path) -> None:
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "release", "status": "building"},
        False,
    )
    await (anyio.Path(record.directory) / "tasks.md").write_text(
        "- [x] Prepare release\n"
    )
    assert await next_lifecycle_action(record, "example") == "verify"


@pytest.mark.anyio
async def test_paused_spike_delivery_lifecycle_allows_completion_and_resume() -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    inventory = await scan_managed_inventory(root)
    skills = {item.metadata.name: item.metadata for item in inventory.skills}
    activate = skills["activate"].lifecycle
    complete = skills["complete"].lifecycle
    assert activate is not None and complete is not None
    assert "paused" in complete.accepts
    assert any(
        t.source == LifecycleState("spiking", kind="spike")
        and t.target == LifecycleState("paused", kind="spike")
        and t.next_skill == "activate"
        for t in complete.transitions
    )
    assert any(
        t.source == LifecycleState("paused", kind="spike")
        and t.target == LifecycleState("spiking", kind="spike")
        for t in activate.transitions
    )


@pytest.mark.anyio
async def test_archived_delivery_supports_completion_resumption() -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    skills = {
        record.metadata.name: record.metadata
        for record in (await scan_managed_inventory(root.parent)).skills
    }

    lifecycle = skills["complete"].lifecycle
    assert lifecycle is not None
    assert "complete" in lifecycle.accepts
    lifecycle = skills["triage"].lifecycle
    assert lifecycle is not None
    assert "committed" in lifecycle.accepts


@pytest.mark.anyio
async def test_revise_accepts_every_prebuild_normal_change_state() -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    skills = {
        record.metadata.name: record.metadata
        for record in (await scan_managed_inventory(root.parent)).skills
    }

    lifecycle = skills["revise"].lifecycle
    assert lifecycle is not None
    assert {"defined", "estimated", "designed", "planned", "distilled"} <= set(
        lifecycle.accepts
    )
    prebuild_transitions = {
        transition.source.status: (transition.target.status, transition.next_skill)
        for transition in lifecycle.transitions
        if transition.source.status
        in {"defined", "estimated", "designed", "planned", "distilled"}
    }
    assert prebuild_transitions == {
        state: ("defined", "estimate")
        for state in ("defined", "estimated", "designed", "planned", "distilled")
    }


@pytest.mark.anyio
async def test_reports_missing_next_skill_and_dead_end() -> None:
    skills = (
        _skill(
            "start",
            LifecycleDeclaration(
                accepts=("defined",),
                creates=("defined",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined"),
                        LifecycleState("planned"),
                        ManagedSkill.REVIEW,
                    ),
                ),
                terminal=(),
            ),
        ),
    )

    codes = {diagnostic.code for diagnostic in analyse_lifecycle(skills).diagnostics}

    assert {"missing-next-skill", "missing-terminal", "dead-end-status"} <= codes


@pytest.mark.anyio
async def test_nested_selectors_participate_in_status_graph() -> None:
    skills = (
        _skill(
            "prepare",
            LifecycleDeclaration(
                accepts=("planned",),
                creates=("planned",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("planned", kind="bugfix"),
                        LifecycleState("complete", kind="bugfix"),
                        None,
                    ),
                ),
                terminal=("complete",),
            ),
        ),
    )

    assert analyse_lifecycle(skills).diagnostics == ()


@pytest.mark.anyio
async def test_reports_unreachable_and_contradictory_transitions() -> None:
    skills = (
        _skill(
            "start",
            LifecycleDeclaration(
                accepts=("defined",),
                creates=("defined",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined"),
                        LifecycleState("planned"),
                        ManagedSkill.BUILD,
                    ),
                    LifecycleTransition(
                        LifecycleState("defined"),
                        LifecycleState("planned"),
                        ManagedSkill.REVIEW,
                    ),
                ),
                terminal=("complete",),
            ),
        ),
        _skill(
            "orphan",
            LifecycleDeclaration(
                accepts=("designed",),
                creates=(),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("designed"), LifecycleState("complete"), None
                    ),
                ),
                terminal=(),
            ),
        ),
        _skill("first-next", None),
        _skill("second-next", None),
    )

    codes = {diagnostic.code for diagnostic in analyse_lifecycle(skills).diagnostics}

    assert {
        "contradictory-transition",
        "unreachable-status",
        "dead-end-status",
    } <= codes


@pytest.mark.anyio
async def test_validates_per_change_state_and_ignored_selection(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="defined")
    selector = target / ".specle" / "current-change"
    selector.write_text("example\n")

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_ignores_malformed_local_context_when_resolving_runtime_state(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="defined")
    (target / ".specle" / "context.json").write_text("not valid json\n")

    snapshot = await read_change_state(target)

    assert (await resolve_change(snapshot, "example")).name == "example"
    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_accepts_a_selected_archived_change_awaiting_completion_resumption(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="complete", archived=True)
    (target / ".specle" / "current-change").write_text("example\n")

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_accepts_unicode_change_names_with_ascii_hyphen_separators(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "révision-東京", status="defined")
    (target / ".specle" / "current-change").write_text("révision-東京\n")

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_reports_non_ascii_dash_in_a_change_name(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "révision—東京", status="defined")

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "invalid change directory name" in diagnostics[0].message


@pytest.mark.anyio
async def test_reports_noncanonical_durable_timestamp(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="defined")
    status_path = target / ".specle" / "changes" / "example" / "status.json"
    status = json.loads(status_path.read_text())
    status["created_at"] = "2026-11-21T20:14:00+11:00"
    status_path.write_text(json.dumps(status))

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "failed type" in diagnostics[0].message


@pytest.mark.anyio
async def test_reports_invalid_status_and_archived_non_completion(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="unknown")
    _write_status(target, "archived", status="defined", archived=True)

    codes = {
        diagnostic.code
        for diagnostic in await validate_runtime_records(target, _runtime_skills())
    }

    assert {"invalid-runtime-state", "archived-not-complete"} <= codes


@pytest.mark.anyio
async def test_accepts_archived_cancelled_change(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "cancelled", status="cancelled", archived=True)

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_accepts_archived_cancelled_spike(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(
        target, "cancelled-spike", status="cancelled", archived=True, kind="spike"
    )

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_packaged_runtime_accepts_archived_cancelled_records_for_every_kind(
    tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1] / "src" / "specle" / "blueprints" / "skills"
    target = tmp_path / "project"
    for kind in ("feature", "bugfix", "refactor", "spike"):
        name = f"cancelled-{kind}"
        _write_status(target, name, status="cancelled", archived=True, kind=kind)

    skills = tuple(
        record.metadata for record in (await scan_managed_inventory(root.parent)).skills
    )
    assert await validate_runtime_records(target, skills) == ()


@pytest.mark.anyio
async def test_accepts_active_cancelled_change(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "active", status="cancelled")

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "states",
    [("complete", "complete"), ("completed", "completed"), ("complete", "completed")],
)
async def test_accepts_resolved_review_evidence_for_an_approved_change(
    tmp_path: Path,
    states: tuple[str, str],
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="approved", review_status="resolved")
    _write_review_findings(
        target,
        "example",
        [
            {"decision": "decline"},
            {
                "decision": "accept",
                "dispatch": {"state": states[0]},
            },
            {
                "decision": "vary",
                "dispatch": {"state": states[1]},
            },
        ],
    )

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
@pytest.mark.parametrize("state", ["pending", "failed", "unknown", {"bad": "state"}])
async def test_unfinished_dispatch_does_not_validate_as_resolved(
    tmp_path: Path, state: object
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="approved", review_status="resolved")
    _write_review_findings(
        target,
        "example",
        [{"decision": "accept", "dispatch": {"state": state}}],
    )
    diagnostics = await validate_runtime_records(target, _runtime_skills())
    assert any("invalid review" in diagnostic.message for diagnostic in diagnostics)


@pytest.mark.anyio
@pytest.mark.parametrize("branch", ["main", "feature/example"])
async def test_accepts_direct_delivery_evidence_for_a_committed_change(
    tmp_path: Path,
    branch: str,
) -> None:
    target = anyio.Path(tmp_path) / "project"
    directory = target / ".specle" / "changes" / "example"
    await directory.mkdir(parents=True)
    status = {
        "$schema": SCHEMA_IDENTIFIERS["change-status"],
        "kind": "feature",
        "status": "committed",
        "created_at": 1795252440,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": {"branch": branch, "commit": "abcdef0"},
        "relationships": [],
        "dependencies": [],
    }
    await (directory / "status.json").write_text(json.dumps(status))
    assert await validate_runtime_records(Path(target), _runtime_skills()) == ()


@pytest.mark.anyio
async def test_rejects_unsettled_or_missing_resolved_review_evidence(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "missing", status="approved", review_status="resolved")
    _write_status(target, "unsettled", status="approved", review_status="resolved")
    _write_review_findings(target, "unsettled", [{"decision": None}])
    _write_status(target, "unreadable", status="approved", review_status="resolved")
    (target / ".specle" / "changes" / "unreadable" / "review-findings.json").mkdir()

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"missing-evidence"}
    assert len(diagnostics) == 3
    assert all("invalid review" in diagnostic.message for diagnostic in diagnostics)


@pytest.mark.anyio
async def test_rejects_unsupported_review_evidence_for_an_approved_change(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="approved", review_status="not-run")

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"missing-evidence"}
    assert "invalid review" in diagnostics[0].message


@pytest.mark.anyio
async def test_reports_duplicate_change_names_across_active_and_archive(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="defined")
    _write_status(target, "example", status="complete", archived=True)

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "duplicate change name" in diagnostics[0].message


@pytest.mark.anyio
async def test_reports_case_folded_duplicate_change_names(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "Foo", status="defined")
    _write_status(target, "foo", status="complete", archived=True)

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert any(
        "duplicate change name" in diagnostic.message for diagnostic in diagnostics
    )


@pytest.mark.anyio
async def test_reports_non_nfc_and_windows_reserved_change_names(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(target, "cafe\u0301", status="defined")
    _write_status(target, "CON", status="defined")

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert len(diagnostics) == 2
    assert all(
        "invalid change directory name" in diagnostic.message
        for diagnostic in diagnostics
    )


@pytest.mark.anyio
async def test_reports_an_implementation_status_for_a_spike(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="building", kind="spike")
    skills = (
        _skill(
            "spike",
            LifecycleDeclaration(
                accepts=("defined", "spiking"),
                creates=("defined",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined", kind="spike"),
                        LifecycleState("spiking", kind="spike"),
                        ManagedSkill.ACTIVATE,
                    ),
                    LifecycleTransition(
                        LifecycleState("spiking", kind="spike"),
                        LifecycleState("complete", kind="spike"),
                        None,
                    ),
                ),
                terminal=("complete",),
            ),
        ),
    )

    diagnostics = await validate_runtime_records(target, skills)

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-status"}


@pytest.mark.anyio
async def test_reports_malformed_status_and_invalid_local_selector(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    directory = target / ".specle" / "changes" / "example"
    directory.mkdir(parents=True)
    (directory / "status.json").write_text("{")
    (target / ".specle" / "current-change").write_text("not-a-change\nsecond\n")

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "malformed JSON" in diagnostics[0].message


@pytest.mark.anyio
async def test_accepts_a_status_symlink_to_a_regular_file(tmp_path: Path) -> None:
    target = tmp_path / "project"
    name = "example"
    _write_status(target, name, status="defined")
    status_path = target / ".specle" / "changes" / name / "status.json"
    source = tmp_path / "status-source.json"
    source.write_text(status_path.read_text())
    status_path.unlink()
    status_path.symlink_to(source)

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_reports_a_non_regular_status_before_reading_it(tmp_path: Path) -> None:
    target = tmp_path / "project"
    name = "example"
    directory = target / ".specle" / "changes" / name
    directory.mkdir(parents=True)
    (directory / "status.json").symlink_to(tmp_path, target_is_directory=True)

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "not a regular file" in diagnostics[0].message


@pytest.mark.anyio
async def test_runtime_validation_reports_malformed_reciprocal_relationship(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "parent",
        status="approved",
        review_status="pass",
        relationships=[
            {
                "change": "fix-parent",
                "type": "bugfix",
                "delivery": "with-related-change",
            }
        ],
    )
    _write_status(
        target,
        "fix-parent",
        status="approved",
        kind="bugfix",
        review_status="pass",
        relationships=[
            {
                "change": "parent",
                "type": "bugfix",
                "delivery": "with-related-change",
            }
        ],
    )

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {
        "invalid-sidecar-relationship",
        "missing-reciprocal-sidecar",
    }


@pytest.mark.anyio
async def test_runtime_validation_reports_an_orphaned_sidecar_relationship(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "fix-parent",
        status="approved",
        kind="bugfix",
        review_status="pass",
        relationships=[
            {
                "change": "parent",
                "type": "origin",
                "delivery": "with-related-change",
            }
        ],
    )

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {
        "missing-reciprocal-parent"
    }


@pytest.mark.anyio
async def test_runtime_validation_preserves_legacy_archived_relationships(
    tmp_path: Path,
) -> None:
    target = tmp_path / "project"
    _write_status(
        target,
        "legacy-fix",
        status="complete",
        archived=True,
        kind="bugfix",
        relationships=[
            {
                "change": "legacy-parent",
                "type": "completion-review-fix",
                "delivery": "with-related-change",
            }
        ],
    )

    assert await validate_runtime_records(target, _runtime_skills()) == ()


@pytest.mark.anyio
async def test_reports_a_broken_current_change_symlink(tmp_path: Path) -> None:
    target = tmp_path / "project"
    _write_status(target, "example", status="defined")
    selector = target / ".specle" / "current-change"
    selector.symlink_to(tmp_path / "missing-current-change")

    diagnostics = await validate_runtime_records(target, _runtime_skills())

    assert {diagnostic.code for diagnostic in diagnostics} == {"invalid-runtime-state"}
    assert "not a regular file" in diagnostics[0].message


def _runtime_skills() -> tuple[SkillMetadata, ...]:
    return (
        _skill(
            "start",
            LifecycleDeclaration(
                accepts=("defined", "verified", "approved", "committed"),
                creates=("defined",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined"), LifecycleState("complete"), None
                    ),
                ),
                terminal=("complete",),
            ),
        ),
        _skill("review", None),
        _skill(
            "spike",
            LifecycleDeclaration(
                accepts=("defined", "spiking"),
                creates=("defined",),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined", kind="spike"),
                        LifecycleState("spiking", kind="spike"),
                        None,
                    ),
                    LifecycleTransition(
                        LifecycleState("spiking", kind="spike"),
                        LifecycleState("complete", kind="spike"),
                        None,
                    ),
                ),
                terminal=("complete",),
            ),
        ),
        _skill(
            "cancel",
            LifecycleDeclaration(
                accepts=("defined",),
                creates=(),
                transitions=(
                    LifecycleTransition(
                        LifecycleState("defined"), LifecycleState("cancelled"), None
                    ),
                ),
                terminal=("cancelled",),
            ),
        ),
    )


def _write_status(
    target: Path,
    name: str,
    *,
    status: str,
    archived: bool = False,
    kind: str = "feature",
    review_status: str = "not-run",
    relationships: list[dict[str, str]] | None = None,
) -> None:
    root = "archive" if archived else "changes"
    directory = target / ".specle" / root / name
    directory.mkdir(parents=True)
    (directory / "status.json").write_text(
        json.dumps(
            {
                "$schema": SCHEMA_IDENTIFIERS["change-status"],
                "kind": kind,
                "status": status,
                "created_at": 1_795_252_440,
                "activated_at": None,
                "progress": {},
                "verification": {"status": "not-run"},
                "review": {"status": review_status},
                "delivery": None,
                "relationships": relationships or [],
                "dependencies": [],
            }
        )
    )


def _write_review_findings(
    target: Path, name: str, items: list[dict[str, object]]
) -> None:
    path = target / ".specle" / "changes" / name / "review-findings.json"
    path.write_text(json.dumps({"sources": [], "items": items}))


def _skill(name: str, lifecycle: LifecycleDeclaration | None) -> SkillMetadata:
    return SkillMetadata(
        name=name,
        specle_group="Test",
        description="Test skill.",
        usage="Use for lifecycle tests.",
        requires=(),
        path=Path(f"/{name}/SKILL.md"),
        lifecycle=lifecycle,
    )


@pytest.mark.anyio
async def test_lifecycle_uses_packaged_declarations_when_installed_skill_is_invalid(
    tmp_path: Path,
) -> None:
    skill = anyio.Path(tmp_path) / ".agents" / "skills" / "review" / "SKILL.md"
    await skill.parent.mkdir(parents=True)
    await skill.write_text(
        "---\nspecle_managed: true\nspecle_group: Quality\nname: [invalid\n---\n"
    )
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "verified"},
        False,
    )
    lifecycle = await Lifecycle.load(tmp_path)
    assert await lifecycle.next_action(record) == "review"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tasks", "expected"),
    [
        ("- [x] Complete\n", "distil"),
        ("- [ ] Remaining\n", "distil"),
        ("- [q] Invalid\n", "tasks"),
    ],
)
async def test_selected_planned_change_next_action_follows_task_completion(
    tmp_path: Path, tasks: str, expected: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": "feature", "status": "planned"}, False
    )
    await (anyio.Path(tmp_path) / "estimate.md").write_text("## T-shirt size\n\nS\n")
    await (anyio.Path(tmp_path) / "tasks.md").write_text(tasks)
    await set_selection(tmp_path, "example")
    assert await record.next_action() == expected


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "tooling", "chore"])
async def test_new_primary_kinds_follow_selected_planning_route(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "defined"}, False
    )
    await set_selection(tmp_path, "example")
    assert await record.next_action() == "estimate"


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["bugfix", "refactor"])
async def test_planned_sidecar_uses_registry_selection(
    tmp_path: Path, kind: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "planned"}, False
    )
    lifecycle = await Lifecycle.load(tmp_path)
    assert await record.next_action(lifecycle) == "activate"
    await set_selection(tmp_path, "example", sidecar=True)
    assert await record.next_action(lifecycle) == "distil"


@pytest.mark.anyio
async def test_declared_route_drives_next_action(tmp_path: Path) -> None:
    from specle.inventory import LifecycleRoute

    record = await _record(
        "example", tmp_path, {"kind": "feature", "status": "defined"}, False
    )
    declaration = LifecycleDeclaration(
        accepts=(),
        creates=(),
        transitions=(),
        terminal=(),
        routes=(LifecycleRoute(("defined",), ("feature",), ("unselected",), 1),),
    )
    skill = SkillMetadata(
        name=ManagedSkill.TRIAGE,
        specle_group="Quality",
        description="",
        usage="",
        requires=(),
        path=tmp_path,
        lifecycle=declaration,
    )
    assert (
        await Lifecycle((skill,), tmp_path).next_action(record) == ManagedSkill.TRIAGE
    )


@pytest.mark.anyio
async def test_unreadable_installed_skills_use_packaged_lifecycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = anyio.Path(tmp_path) / ".agents" / "skills"
    await directory.mkdir(parents=True)
    original = anyio.Path.iterdir

    async def unreadable(path: anyio.Path):
        if path == directory:
            raise PermissionError("skills directory is unreadable")
        async for entry in original(path):
            yield entry

    monkeypatch.setattr(anyio.Path, "iterdir", unreadable)
    lifecycle = await Lifecycle.load(tmp_path)
    record = await _record(
        "example",
        tmp_path / "example",
        {"kind": "feature", "status": "verified"},
        False,
    )
    assert await lifecycle.next_action(record) == "review"


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["bugfix", "refactor"])
@pytest.mark.parametrize(
    ("tasks", "expected"),
    [
        ("- [x] Done\n", "distil"),
        ("- [ ] Open\n", "distil"),
        ("- [q] Invalid\n", "distil"),
    ],
)
async def test_active_planned_sidecar_routes_by_task_completion(
    tmp_path: Path, kind: str, tasks: str, expected: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "planned"}, False
    )
    await (anyio.Path(tmp_path) / "tasks.md").write_text(tasks)
    lifecycle = await Lifecycle.load(tmp_path)
    await set_selection(tmp_path, "example", sidecar=True)
    assert await record.next_action(lifecycle) == expected


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("estimate", "design", "tasks", "expected"),
    [
        ("", "", "- [x] Done\n", "estimate"),
        ("## T-shirt size\n\nM\n", "", "- [x] Done\n", "design"),
        ("## T-shirt size\n\nS\n", "", "- [x] Done\n", "distil"),
        ("## T-shirt size\n\nS\n", "", "", "tasks"),
        ("## T-shirt size\n\nS\n", "", "- [q] Invalid\n", "tasks"),
    ],
)
async def test_planned_change_routes_to_missing_preparation_before_verify(
    tmp_path: Path, estimate: str, design: str, tasks: str, expected: str
) -> None:
    root = anyio.Path(tmp_path)
    directory = root / ".specle" / "changes" / "example"
    record = await _record(
        "example", Path(str(directory)), {"kind": "feature", "status": "planned"}, False
    )
    await (root / ".specle" / "current-change").write_text("example\n")
    await (directory / "estimate.md").write_text(estimate)
    await (directory / "design.md").write_text(design)
    await (directory / "tasks.md").write_text(tasks)
    lifecycle = await Lifecycle.load(tmp_path)
    assert await lifecycle.next_action(record) == expected


@pytest.mark.anyio
@pytest.mark.parametrize("status", ["estimated", "designed"])
async def test_prepared_change_reconciles_tasks_before_build(
    tmp_path: Path, status: str
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": "feature", "status": status}, False
    )
    await set_selection(tmp_path, "example")
    await (anyio.Path(tmp_path) / "estimate.md").write_text("## T-shirt size\n\nS\n")
    await (anyio.Path(tmp_path) / "tasks.md").write_text("- [ ] Work\n")
    assert await record.next_action() == "tasks"


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["feature", "bugfix", "refactor"])
@pytest.mark.parametrize("has_proposal", [True, False])
async def test_distilled_lifecycle_proceeds_to_build(
    tmp_path: Path, kind: str, has_proposal: bool
) -> None:
    record = await _record(
        "example", tmp_path, {"kind": kind, "status": "planned"}, False
    )
    await set_selection(tmp_path, "example", sidecar=kind != "feature")
    if kind == "feature":
        await (anyio.Path(tmp_path) / "estimate.md").write_text(
            "## T-shirt size\n\nS\n"
        )
        await (anyio.Path(tmp_path) / "tasks.md").write_text("- [ ] Work\n")
    assert await record.next_action() == ManagedSkill.DISTIL
    if has_proposal:
        await (anyio.Path(tmp_path) / "capabilities.md").write_text(
            "# Proposed capabilities\n"
        )
    status_path = anyio.Path(tmp_path) / "status.json"
    status = json.loads(await status_path.read_text())
    status["status"] = "distilled"
    await status_path.write_text(json.dumps(status))
    assert (
        await (await _record("example", tmp_path, status, False)).next_action()
        == ManagedSkill.BUILD
    )
