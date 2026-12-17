"""Check the distributed reservation guidance describes supported workflows."""

from pathlib import Path

BLUEPRINTS = Path(__file__).parents[1] / "src" / "specle" / "blueprints"


def test_reservation_policy_defines_session_ownership_and_delegation() -> None:
    policy = (BLUEPRINTS / "policies" / "reservation.md").read_text()
    assert ".reservation.json" in policy
    assert '"owner"' in policy
    assert '"participants"' in policy
    assert '"created_at"' in policy
    assert "host" in policy and "generate" in policy
    assert "delegat" in policy and "session" in policy


def test_activation_checks_reservation_before_resume_mutation() -> None:
    activation = (BLUEPRINTS / "skills" / "activate" / "SKILL.md").read_text()
    assert "reservation.md" in activation
    assert "before any recovery mutation" in activation
    assert "takeover" in activation


def test_shared_entrypoint_applies_reservations_to_mutations() -> None:
    entrypoint = (BLUEPRINTS / "AGENTS.md").read_text()
    assert "reservation.md" in entrypoint
    assert "mutat" in entrypoint


def test_delegation_and_separate_sessions_keep_distinct_ownership() -> None:
    entrypoint = (BLUEPRINTS / "AGENTS.md").read_text()
    session = (BLUEPRINTS / "skills" / "session" / "SKILL.md").read_text()
    assert "delegated" in entrypoint and "owner identity" in entrypoint
    assert "separate" in session and "reservation" in session


def test_pause_and_terminal_workflows_manage_reservation_lifetime() -> None:
    pause = (BLUEPRINTS / "skills" / "pause-spec" / "SKILL.md").read_text()
    cancel = (BLUEPRINTS / "skills" / "cancel" / "SKILL.md").read_text()
    complete = (BLUEPRINTS / "skills" / "complete" / "SKILL.md").read_text()
    assert "retain" in pause.lower() and ".reservation.json" in pause
    for workflow in (cancel, complete):
        assert "reservation.md" in workflow
        assert "reservation" in workflow and "archiv" in workflow


def test_reservation_guidance_preserves_owner_until_archival_succeeds() -> None:
    policy = (BLUEPRINTS / "policies" / "reservation.md").read_text()
    for name in ("complete", "cancel"):
        skill = (BLUEPRINTS / "skills" / name / "SKILL.md").read_text()
        assert "after archival succeeds" in skill
        assert "restore" in skill and "reservation" in skill
    assert "after archival succeeds" in policy
    assert "restore" in policy and "before releasing" in policy
