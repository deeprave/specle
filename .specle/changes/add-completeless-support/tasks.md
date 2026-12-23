# Tasks: Add completeless delivery support

- [ ] 1. Reframe the committed lifecycle contract.
  - [ ] 1.1 Add failing lifecycle, schema, enum, reconciliation, and correction-route tests proving committed remains active and no delivered status exists.
  - [ ] 1.2 Update lifecycle policy, validation, reporting, commit, triage, resolve, revise, review, and sidecar guidance to make committed the post-push endpoint.

- [ ] 2. Add repository-scoped delivery evidence stacks.
  - [ ] 2.1 Add failing compatibility and validation tests for legacy singular evidence, multiple repositories, newest-first branch/request/commit histories, corrective delivery preservation, malformed evidence, and ambiguous selection.
  - [ ] 2.2 Implement normalisation, record writing, repository-scoped selection, safe identifier validation, and argument-safe Git/provider boundaries without discarding existing delivery evidence.

- [ ] 3. Make distillation integrity a prerequisite for capability application.
  - [ ] 3.1 Add failing tests proving distil is the sole `capabilities.md` writer, records proposal/input digests, and exposes latest successful application summaries.
  - [ ] 3.2 Implement `capability-merge.json`, status summaries, matching-proposal idempotence, and digest-mismatch stop-and-revise behaviour without capability or dependency mutation.

- [ ] 4. Refactor complete into model-aware work release.
  - [ ] 4.1 Add failing tests for local-only, local branch, upstream branch, direct upstream, mergeable-open, blocked-open, merged, unavailable-integration, and safe dirty-worktree release states.
  - [ ] 4.2 Implement complete without auto-merge, using recorded model-specific evidence, explicit merge permission, digest-gated capability application, final-delivery-only dependency removal, and safe default-branch synchronisation.

- [ ] 5. Add committed-record reactivation.
  - [ ] 5.1 Add failing activation tests for open-request branch reinstatement from repository-scoped evidence, merged-request rejection, malformed-evidence rejection, and selector preservation on unsafe branch changes.
  - [ ] 5.2 Update activation, status, lifecycle routes, and delivery guidance for explicit reopening of only open committed requests.

- [ ] 6. Add managed archive workflow support.
  - [ ] 6.1 Add failing inventory, index, parity, and lifecycle tests for installed and blueprint `archive` skill metadata and evidence-aware selected/non-current routing.
  - [ ] 6.2 Add installed and blueprint archive skills, managed index support, and lifecycle declarations without creating a mutable CLI subcommand.

- [ ] 7. Implement archive eligibility, cancellation transfer, and sync hand-off.
  - [ ] 7.1 Add failing tests for selected and open-request rejection, unavailable evidence, confirmation-gated closed-unmerged resumable cancellation delegation, confirmed final delivery for each model, bulk eligibility selection, retries, and immutable archives.
  - [ ] 7.2 Implement model-specific evidence inspection, cancellation hand-off that reports cancel's pending decision, local archive mutation, context and sidecar cleanup, and explicit syncspecs hand-off without branch switching or direct inventory delivery.

- [ ] 8. Configure legacy automatic archival.
  - [ ] 8.1 Add failing onboarding tests for one-at-a-time elicitation, default opt-out, missing-overlay migration guidance, and explicit opt-in.
  - [ ] 8.2 Update onboarding, delivery templates and configuration, complete delegation, and migration documentation so legacy mode reuses archive then syncspecs.

- [ ] 9. Render committed work and evidenced next actions.
  - [ ] 9.1 Add failing specs and status tests for text, JSON, CSV, and Markdown output: selected committed next complete, non-current open request next activate or complete, confirmed-final-delivery next archive, and unavailable delivery state.
  - [ ] 9.2 Implement lifecycle next-action, CLI serialisation, and status rendering without regressing historic complete or cancelled inventory.

- [ ] 10. Update capability and workflow documentation.
  - [ ] 10.1 Add or update documentation-contract tests for committed-for-now, evidence stacks, complete release, digest guard, archive/cancel routing, syncspecs delivery, and breaking migration wording.
  - [ ] 10.2 Update installed and blueprint policies, shared workflow entrypoint, skill help and index, and affected capability records.

- [ ] 11. Verify end-to-end compatibility and quality.
  - [ ] 11.1 Add regression scenarios for corrective committed delivery, complete/activate cycles, model-specific final delivery, multi-repository evidence, digest mismatch, cancellation, archive, syncspecs, sidecars, and legacy opt-in.
  - [ ] 11.2 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, and `uv run specle validate . --verbose`; resolve failures within this change.
