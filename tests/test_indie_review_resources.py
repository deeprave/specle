import json
from pathlib import Path

import anyio
import pytest
from jsonschema import Draft202012Validator, FormatChecker
from strictyaml.ruamel import YAML

from specle.inventory import initialise_distribution


@pytest.mark.parametrize(
    ("identity", "scope"),
    [
        ("document:architecture.md", "complete document"),
        ("change:example", "story, requirements, design, acceptance and tasks"),
        ("repository:example", "complete codebase"),
    ],
)
def test_subject_review_without_git_evidence(identity: str, scope: str) -> None:
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    schema_path = (
        source / "skills" / "indie-review" / "resources" / "review-schema.json"
    )
    schema = json.loads(schema_path.read_text())
    review = {
        "version": 1,
        "reviewed_at": "2026-12-23T23:26:24+11:00",
        "target": {
            "kind": "subject",
            "identity": identity,
            "scope": scope,
        },
        "client": "junie",
        "agent": "junie",
        "outcome": "complete",
        "items": [
            {
                "id": "PLAN-1",
                "description": "The plan omits the recovery procedure.",
                "evidence": "The failure-handling section has no recovery step.",
                "recommendation": "Describe how the operation can resume.",
                "references": ["architecture.md:12"],
            }
        ],
    }
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(review)


@pytest.mark.parametrize("kind", ["uncommitted", "worktree"])
def test_worktree_review_records_snapshot_fingerprint(kind: str) -> None:
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    schema_path = (
        source / "skills" / "indie-review" / "resources" / "review-schema.json"
    )
    schema = json.loads(schema_path.read_text())
    review = {
        "version": 1,
        "reviewed_at": "2026-12-23T23:26:24+11:00",
        "target": {
            "kind": kind,
            "identity": "example",
            "scope": kind,
            "base": "abc123",
            "head": "def456",
            "worktree_fingerprint": "sha256:example",
        },
        "branch": "feature/example",
        "client": "junie",
        "agent": "junie",
        "outcome": "complete",
        "items": [],
    }
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(review)


@pytest.mark.anyio
async def test_installed_review_resources_support_config_and_findings(
    tmp_path: Path,
) -> None:
    source = Path(__file__).parents[1] / "src" / "specle" / "blueprints"
    target = anyio.Path(tmp_path / "project")
    await target.mkdir()
    await initialise_distribution(source, Path(target), packaged=True)
    skill = target / ".agents" / "skills" / "indie-review"
    config = YAML(typ="safe").load(
        await (skill / "agents" / "review-agents.yaml").read_text()
    )
    assert any(client["name"] == "junie" for client in config["clients"])
    assert (await (skill / "resources" / "reviewer-prompt.md").read_text()).strip()
    schema = json.loads(await (skill / "resources" / "review-schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    review = {
        "version": 1,
        "reviewed_at": "2026-12-23T23:26:24+11:00",
        "target": {
            "kind": "pr",
            "identity": "example/project#42",
            "scope": "pr:42",
            "base": "abc123",
            "head": "def456",
        },
        "change": "example-change",
        "branch": "feature/example-change",
        "client": "junie",
        "agent": "junie-light",
        "outcome": "complete",
        "items": [
            {
                "id": "UI-1",
                "description": "The save button does not retain the selected value.",
                "evidence": "Saving and reopening the form resets its selection.",
                "references": ["src/form.py:42", {"thread_id": "PRRT-example"}],
                "severity": "P2",
            }
        ],
    }
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(review)
    index = json.loads(
        await (target / ".agents" / "skills" / "specle" / "index.json").read_text()
    )
    assert any(
        entry["name"] == "indie-review"
        for group in index["groups"]
        for entry in group["skills"]
    )
