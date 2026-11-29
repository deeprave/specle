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
8. Before investigation, the workflow SHALL record the worktree baseline so pre-existing work can be distinguished from experimental changes.
9. Before delivery, the workflow SHALL identify and account for experimental worktree changes and offer the user the choice to keep them for follow-up, stash them, or restore the affected files. Specle record-keeping updates, including the spike’s own artifacts and lifecycle records, SHALL be excluded from experimental changes while preserving any pre-existing work.
10. The workflow SHALL perform stash or restore actions only on the user’s explicit direction, preserve pre-existing work, and record the user’s decision and retained experimental work in `outcome.md`.
11. Spike records SHALL follow the configured delivery workflow: commit the investigation records, complete and archive the spike, and commit the resulting archive and lifecycle updates.
12. When the investigation produces no experimental worktree changes, the workflow SHALL record that clean outcome in `outcome.md` so the delivery disposition is clear.
13. When commencing a spike, `activate` SHALL recommend a separate worktree as an option for isolating the investigation; it SHALL NOT automatically stash or disturb existing tracked or untracked work.
14. Before starting an isolated spike worktree, activation SHALL check whether the spike definition has been committed and merged into the project's configured main branch. If the condition is unmet, it SHALL explain the issue and ask the user whether to continue; it SHALL NOT treat the condition as satisfied without evidence.
15. The isolated-worktree option SHALL preserve the existing worktree and use the existing spike record, not silently create a replacement or imply that uncommitted files are present in the new worktree.
16. Activation SHALL choose the worktree before checking its local selector, so a selected spec in the original worktree does not prevent a spike in a separate worktree. The original selection SHALL remain unchanged.
17. Branch-prefix guidance SHALL allow project-appropriate types while explicitly listing `spike`, `docs` and `release` alongside existing standard prefixes.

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

Verify definition without activation, activation of an existing spike, research and completion without duplicate creation, user-directed handling of experimental work, preservation of pre-existing work, clean investigations, isolated-worktree recommendation and committed-main checks, and the specified input/output artifact split. Run the project quality gates. This work does not depend on any future unimplemented spec.
