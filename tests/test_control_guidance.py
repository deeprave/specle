from pathlib import Path

BLUEPRINTS = Path(__file__).parents[1] / "src" / "specle" / "blueprints"


def test_review_guidance_records_and_reads_dispatch_completion() -> None:
    resolve = (BLUEPRINTS / "skills" / "resolve" / "SKILL.md").read_text()
    assert 'dispatch.state: "completed"' in resolve
    assert 'dispatch.state: "complete"' in resolve
    assert "Count either spelling once as completed" in resolve
    assert "never dispatch it again" in resolve
    assert "older installations" in resolve.lower()
    for name in ("review", "triage"):
        guidance = (BLUEPRINTS / "skills" / name / "SKILL.md").read_text()
        assert "`completed`" in guidance and "`complete`" in guidance


def test_verification_and_review_guidance_use_past_tense_results() -> None:
    verify = (BLUEPRINTS / "skills" / "verify" / "SKILL.md").read_text()
    review = (BLUEPRINTS / "skills" / "review" / "SKILL.md").read_text()
    lifecycle = (BLUEPRINTS / "policies" / "lifecycle.md").read_text()
    assert "verification as `passed`" in verify
    assert "FAIL records it as `failed`" in verify
    assert "Historical `pass` and `fail`" in verify
    assert "records review `passed`" in review
    assert "historical `pass` and `fail`" in lifecycle


def test_completion_and_synchronisation_share_archive_responsibility() -> None:
    complete = (BLUEPRINTS / "skills" / "complete" / "SKILL.md").read_text()
    sync = (BLUEPRINTS / "skills" / "sync" / "SKILL.md").read_text()

    assert "sync" in complete and "archiv" in complete.lower()
    assert "do not create or push a separate change archival commit" in complete.lower()
    assert "## Archive completed changes" in sync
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
    pause = (BLUEPRINTS / "skills" / "pause" / "SKILL.md").read_text().lower()

    assert "session register" in activate and "sidecar" in activate
    assert "session association" in pause and "reservation" in pause


def test_session_association_survives_lifecycle_until_cleanup() -> None:
    for name in ("activate", "pause", "complete", "cancel"):
        guidance = (BLUEPRINTS / "skills" / name / "SKILL.md").read_text().lower()
        assert "retain" in guidance and "session association" in guidance
        assert "session clean" in guidance


def test_inventory_guidance_includes_terminal_sidecars_and_sync() -> None:
    specs = (BLUEPRINTS / "skills" / "list" / "SKILL.md").read_text().lower()

    assert all(word in specs for word in ("complete", "cancelled", "sidecar", "sync"))


def test_project_guidance_preserves_selection_and_target_policy() -> None:
    define = (BLUEPRINTS / "skills" / "define" / "SKILL.md").read_text().lower()
    listing = (BLUEPRINTS / "skills" / "list" / "SKILL.md").read_text().lower()
    reservation = (BLUEPRINTS / "workflows" / "reservation.md").read_text().lower()
    reservation_policy = (
        (BLUEPRINTS / "policies" / "reservation.md").read_text().lower()
    )
    assert "current checkout" in define and "specle projects" in define
    assert "target project's applicable guidance" in define
    assert "do not select the definition" in define
    assert (
        "if the project or necessary guidance cannot be resolved unambiguously"
        in define
    )
    assert "global collision checks across active and archived changes" in define
    assert "--all" in listing and "unresolved shared ownership" in listing
    assert "--archive" in listing and "historical" in listing
    assert "project ownership" in reservation and "related change" in reservation
    assert (
        "project ownership" in reservation_policy
        and "related existing change" in reservation_policy
    )


def test_sync_guidance_covers_separate_control_checkout_delivery() -> None:
    sync = (BLUEPRINTS / "skills" / "sync" / "SKILL.md").read_text().lower()

    assert "separate control checkout" in sync
    assert "configured delivery model" in sync
    section = sync.split("## separate control checkout", 1)[1].split("## ", 1)[0]
    assert all(term in section for term in ("model", "default", "branch", "require"))
