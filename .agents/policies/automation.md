---
specle_version: "1.0.0"
specle_managed: true
---

# Workflow automation

Projects select progression in `.agents/project/automation.md`.

## Modes

- **Manual:** after every completed lifecycle skill, report the next step and wait.
- **decision-gated:** after a successful local transition, invoke the unambiguous next owning skill and preserve its full preflight, evidence, and state update.

Missing or unsupported project policy means manual mode.

## Alignment confirmations

A project that selects decision-gated progression may choose independently whether each routine confirmation is `required` or `not required`. Onboarding records the choices in `.agents/project/automation.md` using these labels:

- Post-activation confirmation
- Pre-build confirmation
- Pre-commit confirmation

Interpret an opt-out only when decision-gated mode and all three choices are explicit, complete and unambiguous. Otherwise retain all existing confirmation stops. Manual mode always retains them. A `not required` choice waives only its named confirmation, not the explanation, first-Build alignment summary, lifecycle stage or quality gate. On corrective Build re-entry, valid `first_build_at` already establishes prior entry; do not repeat its routine alignment confirmation.

The pre-commit choice governs the review-to-commit hand-off and local commit confirmation. It never supplies authority for a push, pull request, merge or other external write: `commit` must still obtain any required delivery authorisation under project policy.

## Mandatory stops

Every mode stops for a material requirement or design decision, verification failure and missing delivery authorisation. Review findings enter triage, which stops after its final summary until explicit `resolve`, except when every current finding is declined and no follow-up or review-response action remains: triage records the decisions and proceeds directly to verification. Progression never skips lifecycle skills or authorises an external write.
