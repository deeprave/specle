# Requirements: Allow define spike

## Introduction

A spike is a Specle spec, but its own skill currently combines initial definition with later investigation. This makes creation inconsistent with the common `define` workflow and blurs the activation hand-off.

## Requirements

### 1. Define spikes consistently

**User story:** As a developer, I want to define a spike for later work without starting the investigation or replacing an active selection.

1. `define` SHALL support creating an explicitly named `kind: spike` spec with `status: defined`.
2. Defining a spike SHALL record enough user-directed context to identify the investigation question, scope and research effort without commencing research.
3. Defining a spike SHALL NOT replace `.specle/current-change`, mark the spike `spiking` or `complete`, or perform implementation work.
4. Existing defined spike creation paths and lifecycle guidance SHALL be reconciled so there is one clear owner of definition.

### 2. Activate and conduct an existing spike

**User story:** As a developer, I want activation to conduct the spike I defined without recreating it.

1. Activating an eligible spike SHALL select the existing spec and conduct the investigation for that same record.
2. `activate` SHALL conduct a bounded, conversational investigation, record findings and recommendations for the existing record without creating a duplicate; the spec is completed through the delivery workflow. It MAY make experimental code or worktree changes but SHALL NOT treat them as delivered production implementation.
3. The investigation SHALL preserve its ability to identify a resulting spec when one is created.
4. Lifecycle metadata, next-action reporting, user-facing documentation and installed and blueprint skills SHALL agree on definition, activation, investigation and completion.
5. The standalone `spike` skill SHALL be retired from the managed inventory and its responsibilities assigned to `define`, `estimate` and `activate`.
6. `estimate` SHALL support a spike’s T-shirt research effort without advancing it through normal change planning statuses.
7. A spike SHALL NOT enter `build` or require implementation-delivery verification; its investigation is a conversational exploration.
8. Spike activation SHALL require a completely clean worktree, with no staged, unstaged or untracked files. A new spike investigation SHALL start from the clean configured default branch; no worktree baseline snapshot is retained. This requirement SHALL NOT apply to other spec kinds.
9. Before delivery, the workflow SHALL identify and account for experimental worktree changes and offer the user the choice to keep them for follow-up, stash them, or restore the affected files. Specle record-keeping updates, including the spike’s own artifacts and lifecycle records, SHALL be excluded from experimental changes.
10. The workflow SHALL perform stash or restore actions only on the user’s explicit direction, preserve pre-existing work, and record the user’s decision and retained experimental work in `outcome.md`.
11. Spike records SHALL follow the configured delivery workflow: commit the investigation records, complete and archive the spike, and commit the resulting archive and lifecycle updates.
12. When the investigation produces no experimental worktree changes, the workflow SHALL record that clean outcome in `outcome.md` so the delivery disposition is clear.
13. When commencing a spike, `activate` SHALL recommend a separate worktree as an option for isolating the investigation; it SHALL NOT automatically stash or disturb existing tracked or untracked work.
14. Before starting an isolated spike worktree, activation SHALL check whether the spike definition has been committed and merged into the project's configured delivery target. If the condition is unmet, it SHALL explain the issue and ask the user whether to continue; it SHALL NOT treat the condition as satisfied without evidence.
15. The isolated-worktree option SHALL preserve the existing worktree and use the existing spike record, not silently create a replacement or imply that uncommitted files are present in the new worktree. Resuming a paused spike SHALL use a clean worktree and rebase the recorded WIP branch onto the current configured delivery target before continuing; if conflicts arise, stop for resolution and resume the rebase. Never automatically discard user work.
16. Activation SHALL choose the worktree before checking its local selector, so a selected spec in the original worktree does not prevent a spike in a separate worktree. The original selection SHALL remain unchanged.
17. Branch-prefix guidance SHALL allow project-appropriate types while explicitly listing `spike`, `docs` and `release` alongside existing standard prefixes.
18. On resume, activation SHALL read and preserve existing partial findings and outcome content, and record outstanding investigation questions.
19. Spike record delivery SHALL exclude retained experimental changes unless explicitly authorised. The investigation MAY preserve experimental commits on a UUID-suffixed `spike-wip/<spec-name>-<uuid>` branch without a PR, produce new specs for separate delivery, or do both. Record the WIP branch, commit and remote when applicable in the spike record so they remain discoverable.
20. A spike SHALL support an explicit pause and handoff. Before delivering its in-progress spec records, commit and, when sharing via an upstream, push the separately selected WIP branch first; record the resulting branch and commit in the spike record. `complete` SHALL deliver an isolated progress-record commit, optionally including related new spec records, without experimental commits or marking the spike complete.
21. A paused spike SHALL have status `paused`, and `activate` SHALL resume it as `spiking`. `commit` SHALL distinguish an in-progress pause commit from final delivery and SHALL NOT treat a pause as final `committed` delivery.
22. `status.json` SHALL record the latest `paused_at` and `resumed_at` timestamps, and append a `spike_activity` record at pause with start and stop times; entries MAY include associated WIP branch or created-spec details. The first period starts at activation, subsequent periods at resume, and the final period is recorded when investigation ends.
23. Handoff instructions SHALL support coordination between contributors sharing a spike without requiring a concurrency locking system.
24. Estimate lifecycle metadata SHALL limit the normal `defined` to `estimated` planning transition to `kind: change`; sidecars bypass estimate and spike estimation retains its existing status.
25. Spike estimate guidance SHALL describe investigation effort and risks rather than requiring normal-change implementation file or task counts.
26. A paused spike SHALL be eligible for `commit` to retry a failed or incomplete progress commit or push without resuming the investigation or duplicating its activity history. `complete` SHALL also allow resumption of incomplete paused progress-record delivery.
27. `paused` SHALL be valid only for spikes; validation SHALL reject it for other kinds and next-action reporting SHALL not offer an action for those invalid records.
28. For a paused spike, `complete` SHALL commit only the isolated progress records, use the configured delivery model to merge locally or push a PR and request auto-merge, and preserve `paused` without archiving. It SHALL support retrying the remaining delivery phase without duplicating commits or activity entries.
29. WIP resumption SHALL wait until the progress-record delivery is present on the configured delivery target, then rebase the WIP branch onto that ref, preserving the paused record and partial findings. If delivery remains pending, report it without treating it as merged.
30. A `spiking` spike is already active: its investigation continues without `activate`. `activate` SHALL start defined spikes or resume paused spikes only.
31. Use the configured default branch as the target for local delivery models without assuming `main` or an `origin`; use the configured upstream target for upstream delivery models.
32. Paused progress delivery SHALL require WIP branch and commit evidence only when retained WIP exists. Recommend a spike branch even for a clean investigation; on final spike completion, remove its local branch if it has no commits of its own relative to its configured base, without treating pause as completion.
33. New spike and WIP branches SHALL have consistent compact UUID suffixes (`spike/<spec-name>-<uuid>` and `spike-wip/<spec-name>-<uuid>`). Record actual WIP and delivery branch identities; retries reuse recorded identities rather than creating duplicates. Do not require routine local or remote collision checks for UUID names.
34. On WIP resume, create a fresh UUID-named WIP branch from the recorded previous WIP, capture the exact configured-target commit, rebase the new branch onto that commit and resolve conflicts there before changing tracked status or other records. Preserve the old branch until the replacement is safely available and its identity is durably recorded and, when shared, published; then remove the superseded old branch. Do not overwrite a shared WIP ref or require a force-push.
35. After rebasing, synchronise authoritative spec and archive records before recording the new WIP identity, resumed timestamp or `spiking` status.
36. Create the subsequent isolated progress-record branch from the captured target commit, not the WIP tip, so it excludes all retained experimental commits. If the target has advanced, handle integration and conflicts through the configured delivery model.
37. For local branch delivery, respect Git worktree branch ownership: merge into the configured local target in the worktree that has it checked out, or report the obstruction without disturbing either worktree.

### 3. Separate spike inputs and outputs

**User story:** As a developer, I want a readable investigation brief and a distinct record of the spike’s results.

1. The spike’s `spec.md` SHALL describe the question when applicable, or what the spike is intended to discover or clarify when there is no question; its assumptions, any hypothesis to prove, and likely risks SHALL be stated in human-readable prose.
2. The spike’s `estimate.md` SHALL record effort using the same T-shirt size format as other specs.
3. The spike’s `status.json` SHALL hold its lifecycle state as for other specs, restricted to the applicable spike statuses.
4. `findings.json` SHALL represent the spike’s product: findings, recommendations and outcome. Inputs moved to the brief, estimate or status SHALL be removed from its schema.
5. `outcome.md` SHALL summarise the spike’s inputs and outputs in regular prose.
6. The representation SHALL preserve a way to identify a resulting spec when one is created.
7. The schema and all consumers SHALL be aligned with the new representation. No API or schema version SHALL be bumped without explicit user authorisation and justification.

## Verification

Verify definition without activation, activation of an existing spike, research and completion without duplicate creation, user-directed handling of experimental work, preservation of unrelated work, clean spike checkout requirements, WIP rebase and conflict handling, pause commit recovery, clean investigations, isolated-worktree recommendation and committed-target checks, and the specified input/output artifact split. Exercise the implemented pause, record delivery, repeated resume and WIP replacement in a disposable Git repository, including the captured rebase target as the record-branch base, durable record references, failures, local and remote branch cleanup, conflict handling, and target-branch ownership across worktrees; inspect refs to confirm there are no unlinked or dead-end branches and no need for fsck cleanup. Run the project quality gates. This work does not depend on any future unimplemented spec.
