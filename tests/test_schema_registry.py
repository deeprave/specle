from __future__ import annotations

import json
from pathlib import Path

import anyio
import pytest
from jsonschema import Draft202012Validator

from specle.schema_registry import (
    SCHEMA_IDENTIFIERS,
    SchemaRegistryError,
    export_schemas,
    load_schema,
    validate_instance,
)


@pytest.mark.anyio
async def test_review_findings_contract_and_export(tmp_path: Path) -> None:
    identifier = "specle://schemas/review-findings/1.0"
    minimal = {"$schema": identifier, "sources": [], "items": []}
    assert await validate_instance(minimal) == identifier
    schema = await load_schema(identifier)
    Draft202012Validator(schema).validate({"sources": [{"id": "old"}], "items": []})
    Draft202012Validator(schema).validate(
        {
            "sources": [{"id": "old", "reviewed_at": "2026-11-21T21:18:00+11:00"}],
            "items": [],
        }
    )
    detailed = {
        **minimal,
        "sources": [
            {
                "id": "s1",
                "reviewed_at": 1,
                "review_phase": "pr",
                "implementation_revision": "abc",
            }
        ],
        "items": [
            {
                "id": "i1",
                "category": "correctness",
                "missed_by": ["review"],
                "cause": "missing check",
                "affected_areas": ["delivery"],
                "outcome": "fixed",
            }
        ],
        "resolutions": [
            {
                "outcome": "resolved",
                "resolved_at": 2,
                "source_ids": ["s1"],
                "item_ids": ["i1"],
                "counts": {
                    "total": 1,
                    "accepted": 1,
                    "varied": 0,
                    "no_action": 0,
                    "dispatched": 1,
                    "completed": 1,
                    "pending": 0,
                    "failed": 0,
                },
            }
        ],
        "extension": {"retained": True},
    }
    assert await validate_instance(detailed) == identifier
    dispatches = {
        **minimal,
        "items": [
            {"id": "legacy", "dispatch": {"state": "complete"}},
            {"id": "current", "dispatch": {"state": "completed"}},
            {"id": "unfinished", "dispatch": {"state": "pending"}},
        ],
    }
    assert await validate_instance(dispatches) == identifier
    destination = tmp_path / "schemas"
    await export_schemas(destination)
    assert await (anyio.Path(destination) / "review-findings" / "1.0.json").is_file()
    detailed["resolutions"][0]["counts"]["total"] = -1
    with pytest.raises(SchemaRegistryError):
        await validate_instance(detailed)


@pytest.mark.anyio
async def test_spike_activity_preserves_periods_and_extension_context() -> None:
    record = _change_status(created_at=1)
    record.update(
        kind="spike",
        status="paused",
        paused_at=3,
        resumed_at=2,
        spike_activity=[
            {
                "started_at": 1,
                "stopped_at": 3,
                "branch": "spike/example/wip",
                "changes": ["add-example"],
            }
        ],
    )
    assert await validate_instance(record) == SCHEMA_IDENTIFIERS["change-status"]
    record["spike_base_commit"] = "abc123"
    assert await validate_instance(record) == SCHEMA_IDENTIFIERS["change-status"]
    record["spike_base_commit"] = ""
    with pytest.raises(SchemaRegistryError):
        await validate_instance(record)


@pytest.mark.anyio
async def test_normal_build_evidence_and_pause_marker_contracts() -> None:
    record = _change_status(created_at=1)
    record["first_build_at"] = 2
    assert await validate_instance(record) == SCHEMA_IDENTIFIERS["change-status"]

    record["first_build_at"] = "first"
    with pytest.raises(SchemaRegistryError):
        await validate_instance(record)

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
        "restart_acceptance": "- [ ] **Scenario**: Documentation is correct\n",
    }
    assert await validate_instance(marker) == SCHEMA_IDENTIFIERS["pause-marker"]

    marker["suspended"] = False
    with pytest.raises(SchemaRegistryError):
        await validate_instance(marker)
    marker["suspended"] = True
    del marker["stash_ref"]
    with pytest.raises(SchemaRegistryError):
        await validate_instance(marker)
    record["spike_base_commit"] = "abc123"
    record["spike_activity"] = [{"started_at": "yesterday", "stopped_at": 3}]
    with pytest.raises(SchemaRegistryError):
        await validate_instance(record)


@pytest.mark.anyio
async def test_loads_packaged_change_status_schema() -> None:
    schema = await load_schema(SCHEMA_IDENTIFIERS["change-status"])

    assert schema["$id"] == SCHEMA_IDENTIFIERS["change-status"]
    assert (
        await validate_instance(
            {
                "$schema": SCHEMA_IDENTIFIERS["change-status"],
                "kind": "feature",
                "status": "defined",
                "created_at": 1_795_252_440,
                "activated_at": None,
                "progress": {},
                "verification": {"status": "not-run"},
                "review": {"status": "not-run"},
                "delivery": None,
                "relationships": [],
                "dependencies": [],
            }
        )
        == SCHEMA_IDENTIFIERS["change-status"]
    )


@pytest.mark.anyio
async def test_context_contract_accepts_handoff_collections_and_extensions() -> None:
    instance = {
        "$schema": SCHEMA_IDENTIFIERS["context"],
        "milestones": [
            {
                "date_added": "2026-11-26T10:26:00+11:00",
                "subject": "Completed the initial design",
                "change": "resurrect-context-json",
                "detail": {"why": ["handoff", "continuity"]},
                "agent_note": True,
            }
        ],
        "todos": [
            {
                "date_added": "2026-11-21T20:14:00+10:00",
                "subject": "Consider the local branch model",
                "detail": ["investigate", {"later": None}],
            }
        ],
        "directives": [
            {"subject": "Do not create speculative concurrency handling", "detail": 3}
        ],
        "project_handoff": {"owner": "developer"},
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["context"]


@pytest.mark.parametrize(
    "instance",
    [
        {"$schema": "specle://schemas/context/1.0", "milestones": [{}]},
        {
            "$schema": "specle://schemas/context/1.0",
            "todos": [{"date_added": 1, "subject": ""}],
        },
        {
            "$schema": "specle://schemas/context/1.0",
            "directives": [{"subject": ""}],
        },
    ],
)
@pytest.mark.anyio
async def test_context_contract_rejects_invalid_recognised_items(
    instance: dict[str, object],
) -> None:
    with pytest.raises(SchemaRegistryError):
        await validate_instance(instance)


@pytest.mark.anyio
async def test_context_contract_accepts_a_minimal_document_and_exports_its_schema(
    tmp_path: Path,
) -> None:
    instance = {"$schema": SCHEMA_IDENTIFIERS["context"]}

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["context"]
    destination = tmp_path / "schemas"
    await export_schemas(destination)
    assert (destination / "context" / "1.0.json").is_file()


@pytest.mark.parametrize("collection", ["milestones", "todos"])
@pytest.mark.parametrize("value", ["", 1_795_252_440, True])
@pytest.mark.anyio
async def test_context_contract_rejects_empty_or_non_string_date_added(
    collection: str, value: object
) -> None:
    instance = {
        "$schema": SCHEMA_IDENTIFIERS["context"],
        collection: [{"date_added": value, "subject": "Recorded"}],
    }

    with pytest.raises(SchemaRegistryError):
        await validate_instance(instance)


@pytest.mark.parametrize("collection", ["milestones", "todos"])
@pytest.mark.parametrize(
    "value",
    [
        "Tuesday morning",
        "2026-11-21",
        "2026-11-21T20:14:00Z",
        "2026-11-21T20:14:00",
    ],
)
@pytest.mark.anyio
async def test_context_contract_accepts_human_readable_local_date_added(
    collection: str, value: str
) -> None:
    instance = {
        "$schema": SCHEMA_IDENTIFIERS["context"],
        collection: [{"date_added": value, "subject": "Recorded"}],
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["context"]


@pytest.mark.parametrize(
    "instance",
    [
        {"$schema": SCHEMA_IDENTIFIERS["context"], "todos": {}},
        {
            "$schema": SCHEMA_IDENTIFIERS["context"],
            "todos": [
                {
                    "date_added": "2026-11-21T20:14:00+10:00",
                    "subject": "A todo",
                    "change": "",
                }
            ],
        },
    ],
)
@pytest.mark.anyio
async def test_context_contract_rejects_invalid_collection_shapes(
    instance: dict[str, object],
) -> None:
    with pytest.raises(SchemaRegistryError):
        await validate_instance(instance)


@pytest.mark.anyio
async def test_uses_package_owned_schema_identifiers(tmp_path: Path) -> None:
    assert all(
        identifier.startswith("specle://schemas/")
        for identifier in SCHEMA_IDENTIFIERS.values()
    )

    destination = tmp_path / "schemas"
    await export_schemas(destination)
    registry = json.loads((destination / "registry.json").read_text())

    assert all(identifier.startswith("specle://schemas/") for identifier in registry)


@pytest.mark.anyio
async def test_rejects_unknown_and_invalid_contract_instances() -> None:
    with pytest.raises(SchemaRegistryError, match="missing string"):
        await validate_instance({})
    with pytest.raises(SchemaRegistryError, match="unknown schema"):
        await validate_instance({"$schema": "https://example.invalid/schema"})
    with pytest.raises(SchemaRegistryError, match="failed required"):
        await validate_instance(
            {
                "$schema": SCHEMA_IDENTIFIERS["change-status"],
                "kind": "feature",
                "status": "defined",
            }
        )


@pytest.mark.anyio
async def test_change_status_validation_rejects_noncanonical_durable_timestamp() -> (
    None
):
    instance = _change_status(created_at="not-a-timestamp")

    with pytest.raises(SchemaRegistryError, match="failed type"):
        await validate_instance(instance)


@pytest.mark.anyio
async def test_change_status_validates_optional_lifecycle_timestamps() -> None:
    instance = _change_status(created_at=1_795_252_440)
    instance["updated_at"] = 1_795_252_441
    instance["archived_at"] = 1_795_252_442.5
    instance["cancelled_at"] = 1_795_252_443

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]

    instance["updated_at"] = "tomorrow"

    with pytest.raises(SchemaRegistryError, match="failed type"):
        await validate_instance(instance)

    instance["updated_at"] = 1_795_252_441
    instance["cancelled_at"] = "tomorrow"

    with pytest.raises(SchemaRegistryError, match="failed type"):
        await validate_instance(instance)


@pytest.mark.anyio
async def test_change_status_retains_delivery_while_followup_is_pending() -> None:
    instance = _change_status(created_at=1_795_252_440)
    instance["delivery"] = {
        "reference": "https://example.invalid/pull/1",
        "head_branch": "feature/example",
        "target_branch": "main",
        "follow_up": {"state": "pending"},
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]


@pytest.mark.anyio
async def test_change_status_retains_previous_delivery_with_followup() -> None:
    instance = _change_status(created_at=1_795_252_440)
    instance["delivery"] = {
        "reference": "https://example.invalid/pull/2",
        "head_branch": "feature/example-followup",
        "target_branch": "feature/example",
        "follow_up": {"state": "pending"},
        "previous": [
            {
                "reference": "https://example.invalid/pull/1",
                "head_branch": "feature/example",
                "target_branch": "main",
            }
        ],
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]


@pytest.mark.anyio
async def test_change_status_validates_completion_delivery_evidence() -> None:
    instance = _change_status(created_at=1_795_252_440)
    instance["delivery"] = {
        "reference": "https://github.com/deeprave/specle/pull/36",
        "head_branch": "feature/example",
        "target_branch": "main",
        "completion": {
            "reference": "https://github.com/deeprave/specle/pull/36",
            "head_branch": "feature/example",
            "target_branch": "main",
        },
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]

    instance["delivery"]["completion"]["commit"] = "abcdef0"

    with pytest.raises(SchemaRegistryError, match="failed additionalProperties"):
        await validate_instance(instance)

    del instance["delivery"]["completion"]["commit"]
    instance["delivery"]["completion"]["event"] = "pull-request-open"

    with pytest.raises(SchemaRegistryError, match="failed additionalProperties"):
        await validate_instance(instance)

    del instance["delivery"]["completion"]["event"]
    del instance["delivery"]["completion"]["reference"]

    with pytest.raises(SchemaRegistryError, match="failed required"):
        await validate_instance(instance)


@pytest.mark.anyio
async def test_change_status_accepts_direct_delivery_without_completion_evidence() -> (
    None
):
    instance = _change_status(created_at=1_795_252_440)
    instance["delivery"] = {
        "branch": "main",
        "commit": "abcdef0",
        "event": "direct-push",
    }

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]


@pytest.mark.anyio
async def test_change_status_accepts_a_concurrent_delivery_relationship() -> None:
    instance = _change_status(created_at=1_795_252_440)
    instance["relationships"] = [
        {
            "change": "fix-example",
            "type": "bugfix",
            "delivery": "with-related-change",
        }
    ]

    assert await validate_instance(instance) == SCHEMA_IDENTIFIERS["change-status"]

    instance["relationships"][0]["delivery"] = ""

    with pytest.raises(SchemaRegistryError, match="minLength"):
        await validate_instance(instance)


def _change_status(*, created_at: str | float) -> dict[str, object]:
    return {
        "$schema": SCHEMA_IDENTIFIERS["change-status"],
        "kind": "feature",
        "status": "defined",
        "created_at": created_at,
        "activated_at": None,
        "progress": {},
        "verification": {"status": "not-run"},
        "review": {"status": "not-run"},
        "delivery": None,
        "relationships": [],
        "dependencies": [],
    }


@pytest.mark.anyio
async def test_exports_complete_schema_tree_safely(tmp_path: Path) -> None:
    destination = tmp_path / "schemas"

    assert await export_schemas(destination) == destination
    assert (destination / "change-status" / "1.0.json").is_file()
    with pytest.raises(SchemaRegistryError, match="already exists"):
        await export_schemas(destination)

    await export_schemas(destination, force=True)
    assert (destination / "registry.json").is_file()


@pytest.mark.anyio
async def test_accepts_agent_meaningful_tracker_locators(tmp_path: Path) -> None:
    assert (
        await validate_instance(
            {
                "$schema": SCHEMA_IDENTIFIERS["tracker-links"],
                "sources": [
                    {
                        "system": "tracker-mcp",
                        "kind": "issue",
                        "id": "42",
                        "url": "mcp://tracker/issues/42",
                    }
                ],
                "destination": {
                    "system": "tracker-mcp",
                    "kind": "issue",
                    "id": "42",
                    "url": "tcp://tracker.internal:9000/issues/42",
                },
            }
        )
        == SCHEMA_IDENTIFIERS["tracker-links"]
    )

    findings = {
        "$schema": SCHEMA_IDENTIFIERS["findings"],
        "findings": ["Evidence"],
        "recommendations": ["Proceed"],
        "outcome": "Question answered",
        "outcome_change": None,
    }
    assert await validate_instance(findings) == SCHEMA_IDENTIFIERS["findings"]
    with pytest.raises(SchemaRegistryError, match="failed type"):
        await validate_instance({**findings, "outcome": []})
    destination = tmp_path / "schemas"
    await export_schemas(destination)
    assert (
        json.loads((destination / "registry.json").read_text())[
            SCHEMA_IDENTIFIERS["change-status"]
        ]
        == "change-status/1.0.json"
    )
    file_destination = tmp_path / "file"
    file_destination.write_text("old")
    await export_schemas(file_destination, force=True)
    assert (file_destination / "registry.json").is_file()


@pytest.mark.anyio
async def test_change_status_schema_rejects_unknown_status_and_kind(
    tmp_path: Path,
) -> None:
    from specle.schema_registry import export_schemas

    record = {
        "$schema": SCHEMA_IDENTIFIERS["change-status"],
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
    for key in ("kind", "status"):
        with pytest.raises(SchemaRegistryError):
            await validate_instance({**record, key: "unknown"})
    destination = tmp_path / "schemas"
    await export_schemas(destination)
    registry = json.loads(await (anyio.Path(destination) / "registry.json").read_text())
    assert registry[SCHEMA_IDENTIFIERS["change-status"]] == "change-status/1.0.json"
    assert await (anyio.Path(destination) / "change-status" / "1.0.json").is_file()


@pytest.mark.anyio
async def test_malformed_change_schema_reports_schema_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.schema_registry as registry

    root = anyio.Path(tmp_path) / "schemas" / "change-status"
    await root.mkdir(parents=True)
    await (root / "1.0.json").write_text(
        json.dumps(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$id": SCHEMA_IDENTIFIERS["change-status"],
                "properties": "not-an-object",
            }
        )
    )
    monkeypatch.setattr(registry, "files", lambda package: tmp_path)
    with pytest.raises(SchemaRegistryError, match="schema resource is invalid"):
        await load_schema(SCHEMA_IDENTIFIERS["change-status"])


@pytest.mark.anyio
async def test_change_schema_enum_drift_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.schema_registry as registry

    root = anyio.Path(tmp_path) / "schemas" / "change-status"
    await root.mkdir(parents=True)
    await (root / "1.0.json").write_text(
        json.dumps(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$id": SCHEMA_IDENTIFIERS["change-status"],
                "type": "object",
                "properties": {
                    "kind": {"enum": ["feature"]},
                    "status": {"enum": ["defined"]},
                },
            }
        )
    )
    monkeypatch.setattr(registry, "files", lambda package: tmp_path)
    with pytest.raises(SchemaRegistryError, match="disagree with enums"):
        await load_schema(SCHEMA_IDENTIFIERS["change-status"])
