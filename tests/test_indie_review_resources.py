import json
from pathlib import Path

import anyio
import pytest
from jsonschema import Draft202012Validator, FormatChecker
from strictyaml.ruamel import YAML

from specle.inventory import initialise_distribution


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
