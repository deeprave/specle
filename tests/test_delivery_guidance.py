from pathlib import Path


def test_archived_records_are_immutable_to_triage_and_resolve() -> None:
    triage = _blueprint("triage")

    assert "Archived records do not enter triage." in triage
    assert "Do not modify an archived record." in triage


def test_activation_explains_before_policy_controlled_confirmation() -> None:
    activate = _blueprint("activate")

    assert "invoke `explain`" in activate
    assert "post-activation confirmation to `not required`" in activate
    assert "Request confirmation and wait" in activate
    assert "Present the explanation in either case" in activate


def test_build_alignment_distinguishes_first_entry_and_correction() -> None:
    build = _blueprint("build")

    assert "first Build entry" in build
    assert "valid numeric `first_build_at`" in build
    assert "corrective" in build
    assert "pre-build confirmation" in build


def test_all_declined_triage_continues_to_verification() -> None:
    triage = _blueprint("triage")

    assert "every current finding is declined" in triage
    assert "no follow-up or review-response action" in triage
    assert "invoke `verify" in triage


def _blueprint(name: str) -> str:
    return (
        Path(__file__).parents[1]
        / "src"
        / "specle"
        / "blueprints"
        / "skills"
        / name
        / "SKILL.md"
    ).read_text()
