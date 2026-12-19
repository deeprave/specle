from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "root",
    [Path(".agents"), Path("src/specle/blueprints")],
    ids=["installed", "blueprint"],
)
def test_define_sidecar_contracts_and_invocation(root: Path) -> None:
    content = (root / "skills/define/SKILL.md").read_text()
    bugfix = (
        content.split("## Bugfix definition and initial plan", 1)[1]
        .split("\n## ", 1)[0]
        .lower()
    )
    refactor = (
        content.split("## Refactor definition and initial plan", 1)[1]
        .split("\n## ", 1)[0]
        .lower()
    )

    assert "define [<type>] <slug>" in content
    assert all(
        f"`{kind}`" in content for kind in ("change", "bugfix", "refactor", "spike")
    )
    assert "defaults to `change`" in content
    assert all(
        term in bugfix
        for term in ("actual", "expected", "reproduce", "regression", "tasks.md")
    )
    assert all(
        term in refactor
        for term in ("current", "target", "invariants", "baseline", "tasks.md")
    )


@pytest.mark.parametrize(
    "root",
    [Path(".agents"), Path("src/specle/blueprints")],
    ids=["installed", "blueprint"],
)
def test_activation_prepares_sidecars_without_replacing_selection(root: Path) -> None:
    activation = (root / "skills/activate/SKILL.md").read_text()
    preparation = (root / "workflows/sidecar-preparation.md").read_text()

    assert "`sidecar-preparation` workflow" in activation
    assert "preserve `.specle/current-change`" in activation
    assert "first transition to `building`" in preparation
    assert "regression" in preparation and "invariants" in preparation
