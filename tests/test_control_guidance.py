from pathlib import Path

BLUEPRINTS = Path(__file__).parents[1] / "src" / "specle" / "blueprints"


def test_completion_and_synchronisation_share_archive_responsibility() -> None:
    complete = (BLUEPRINTS / "skills" / "complete" / "SKILL.md").read_text()
    sync = (BLUEPRINTS / "skills" / "syncspecs" / "SKILL.md").read_text()

    assert "syncspecs" in complete and "archiv" in complete.lower()
    assert "do not create or push a separate spec archival commit" in complete.lower()
    assert "## Archive completed specs" in sync
    assert "control directory" in sync.lower()
    assert "git repository containing it" in sync.lower()


def test_session_workflow_uses_its_own_reservation_and_binding() -> None:
    session = (BLUEPRINTS / "skills" / "session" / "SKILL.md").read_text().lower()

    assert "specle.dir" in session
    assert "reservation" in session and "own identity" in session
    assert "originating session checks" in session
    assert "absolute resolved control-directory path" in session


def test_shared_context_policy_requires_a_short_lock() -> None:
    context = (BLUEPRINTS / "policies" / "context.md").read_text().lower()

    assert "specle lock --context" in context
    assert "reread" in context


def test_session_registration_covers_activation_and_pause() -> None:
    activate = (BLUEPRINTS / "skills" / "activate" / "SKILL.md").read_text().lower()
    pause = (BLUEPRINTS / "skills" / "pause-spec" / "SKILL.md").read_text().lower()

    assert "session register" in activate and "sidecar" in activate
    assert "session association" in pause and "reservation" in pause


def test_session_association_survives_lifecycle_until_cleanup() -> None:
    for name in ("activate", "pause-spec", "complete", "cancel"):
        guidance = (BLUEPRINTS / "skills" / name / "SKILL.md").read_text().lower()
        assert "retain" in guidance and "session association" in guidance
        assert "session clean" in guidance


def test_session_clean_can_remove_unneeded_main_worktree_association() -> None:
    session = (BLUEPRINTS / "skills" / "session" / "SKILL.md").read_text().lower()
    cleanup = session.split("## clean a worktree", 1)[1].split("## ", 1)[0]
    assert all(word in cleanup for word in ("main", "association", "revision"))


def test_inventory_guidance_includes_terminal_sidecars_and_syncspecs() -> None:
    specs = (BLUEPRINTS / "skills" / "specs" / "SKILL.md").read_text().lower()

    assert all(
        word in specs for word in ("complete", "cancelled", "sidecar", "syncspecs")
    )


def test_sync_guidance_covers_separate_control_checkout_delivery() -> None:
    sync = (BLUEPRINTS / "skills" / "syncspecs" / "SKILL.md").read_text().lower()

    assert "separate control checkout" in sync
    assert "configured delivery model" in sync
    section = sync.split("## separate control checkout", 1)[1].split("## ", 1)[0]
    assert all(term in section for term in ("model", "default", "branch", "require"))
