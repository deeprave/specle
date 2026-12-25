# Requirements: stage capability changes until delivery

## Requirement 1: Preserve confirmed and pending capabilities

1. Capability documents SHALL retain their confirmed content before a clearly identified addendum; existing documents without an addendum SHALL remain valid and their content SHALL be treated as confirmed.
2. An addendum SHALL identify each contributing change and describe its pending additions, modifications, deletions and conflicts without prematurely overwriting confirmed content. Pending sections SHALL be visible to agents working on subsequent changes.
3. Multiple changes MAY stage incremental or conflicting capability updates. Reconciling one change SHALL preserve unrelated pending sections and existing confirmed content except for agreed changes.
4. Pending content SHALL reflect work actually implemented and be updated as that work changes, without creating duplicate sections. A closed unmerged PR SHALL retain its pending section while the change remains active; cancelling the change or freshly restarting a detached paused sidecar SHALL remove its pending sections without changing confirmed content or other changes' sections. Unmerged or closed work SHALL NOT be represented as confirmed.

## Requirement 2: Reconcile on the delivery event

1. A reusable managed capability merge workflow SHALL describe staging, comparison, conflict handling, finalisation and failure boundaries for all applicable skills.
2. For delivery directly to the default branch, reconciliation SHALL occur after the configured direct delivery succeeds. For branch delivery, it SHALL occur when the relevant work reaches the default branch; merging only to an intermediate branch SHALL NOT confirm it.
3. Finalisation SHALL reconcile delivered effects against the latest confirmed capability text and other staged additions, resolving conflicts before changing confirmed content. Undelivered effects SHALL remain pending; remove the relevant section only when no effects remain. Earlier evidenced deliveries SHALL be reconcilable while a later follow-up remains active, without finalising or disrupting that follow-up.
4. Failed or ambiguous reconciliation SHALL preserve confirmed and pending information, report the issue and allow user-directed resolution and retry. Use the existing capability and change locks, releasing them before user interaction.
5. Current completion, follow-up, session and `sync` archival responsibilities SHALL remain intact; `sync` remains the archival workflow. Checkout updates SHALL preserve affected pending capability files with the existing collision, index and recovery safeguards.
6. Parent cancellation SHALL remove pending capability sections belonging to each sidecar it resets before erasing the records that identify those sidecars, preserving separately developed sidecars and recoverable state.

## Requirement 3: Documentation and verification

1. Update affected installed and blueprint skills, shared workflows, capability guidance and user-facing documentation so agents distinguish pending from confirmed capabilities.
2. Verify direct and branch delivery, intermediate-branch merges, multiple pending changes, conflicts, revisions, closed unmerged work, retry and backward-compatible existing capability documents using meaningful behaviour checks and the available skill verification approach.

## Boundaries

Each change belongs to one project and repository. A future epic or initiative may coordinate separate project changes; that is outside this change. Do not add repository-scoped delivery stacks, a separate archive skill, a legacy archival preference, or digest-based capability application records. `refactor-specle-validate` addresses structured capability action validation separately; do not infer a dependency.
