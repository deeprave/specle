# Proposed capability changes: stage capability changes until delivery

## Updated: capability-records

Extend **Maintain current capability records** to distinguish confirmed text from per-change pending sections. Existing documents without an addendum remain confirmed. Update the **Complete a change** and **Cancel a change** scenarios to reconcile delivered sections and remove cancelled sections without disturbing other content.

- **WHEN** implemented work affects a capability before final delivery
- **THEN** its change-specific pending section is visible without replacing confirmed capability content.
- **WHEN** multiple changes stage incremental or conflicting updates
- **THEN** reconciliation compares the delivered section with confirmed and other pending content and preserves unrelated sections.

## Updated: delivery

Update **Apply capability changes** and **Reconcile a proposal with the current record** to use a shared capability merge workflow at the configured default-branch delivery event. Preserve the existing completion and sync archival model.

- **WHEN** direct delivery succeeds or a branch reaches the default branch
- **THEN** the delivered change's pending sections are reconciled and removed only after success.
- **WHEN** a PR closes without merging
- **THEN** its pending sections remain while the change is active.

## Updated: workflow

Extend shared-procedure and cancellation scenarios to stage actual implemented capability changes, preserve affected capability files across checkout updates, refresh follow-up and remove the cancelled change's, reset sidecars' and freshly detached sidecars' sections. Preserve existing change selection, session and archival boundaries.

Sources: `story.md`, `requirements.md` and `design.md` in this change.

- **WHEN** an earlier delivery reaches the default branch while follow-up remains active
- **THEN** its evidenced effects can be reconciled without completing or disturbing the follow-up.
