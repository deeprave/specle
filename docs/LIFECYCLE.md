# Change lifecycle

Specle records each change's kind and lifecycle status in its shared `status.json`. The authoritative workflow rules are in `.agents/policies/lifecycle.md` and the applicable managed skills. `specle status` reports the selected worktree context; `specle list` lists active and queued records.

## Kinds

| Kind | Purpose | Selection and preparation |
| --- | --- | --- |
| `feature`, `tooling`, `chore` | Primary work classified by its intent. | Selected; estimate, design where needed, tasks and capability distillation precede Build. |
| `release` | Version and release preparation. | Selected; requires a story, minimal requirements and tasks. A capability proposal is not required. |
| `docs` | Requirements-led documentation work. | A named sidecar; requires a story and requirements, but not a detailed task plan. |
| `bugfix` | Bounded defect correction. | A named sidecar; definition includes a test-first task plan. |
| `refactor` | Behaviour-preserving restructuring. | A named sidecar; definition includes invariants and an incremental task plan. |
| `spike` | Bounded investigation. | Selected investigation; it does not enter implementation Build. |

`define [<type>] <slug>` creates an unselected record. When no type is supplied, the agent classifies primary work as `feature`, `tooling` or `chore`, choosing `feature` if the intent is ambiguous. `activate` selects a primary change, release or spike, or registers a named bugfix, refactor or docs sidecar without replacing the current selection. Release procedures use project configuration and may reference an optional project-owned local release skill. Documentation work prioritises readability and uses applicable configured validation tools; rendering Markdown to PDF is one possible aid for manual review.

## Statuses and next actions

| Status | Meaning | Next action |
| --- | --- | --- |
| `defined` | A work artifact exists but work has not started. | `activate <change-name>` when unselected. |
| `estimated` | Complexity has been assessed. | `design` or `tasks`. |
| `designed` | Technical design exists. | `tasks`. |
| `planned` | Required preparation is complete. | `distil` for ordinary selected change work; a selected release or active docs sidecar may proceed to Build. |
| `distilled` | Capability impact has been assessed. | `build` when selected. |
| `building` | Implementation is underway or requires verification. | `build`, then `verify`. |
| `spiking` | An investigation is active. | Continue the investigation; `complete` when finished. |
| `paused` | A spike is paused. | `activate` to resume; `sync` can synchronise records. |
| `verified` | Verification passed. | `review`. |
| `approved` | Local review passed. | `commit`. |
| `committed` | Delivery evidence was recorded. | `complete`, or `triage <change-name>` for feedback. |
| `review-findings` | Review findings require decisions. | `triage`. |
| `triaged` | Decisions are recorded and routes are ready. | `resolve`. |
| `complete` | Completion is recorded, while final delivery or archival may remain. | `complete` until final delivery succeeds, then `sync`. |
| `cancelled` | Work ended without asserting delivery. | `sync` when the record is still active. |

Normal change work generally follows `activate` → `estimate` → `design` when needed → `tasks` → `distil` → `build` → `verify` → `review` → `commit` → `complete`. Release and docs preparation uses the kind-specific requirements above. A first Build presents an alignment summary and obtains confirmation unless complete project automation policy disables that confirmation. Later corrective Build entries retain `first_build_at` and do not repeat the routine first-Build confirmation.

For new changes with requirements, definition also creates `acceptance.md` as a scenario checklist. Verification assesses and checks each scenario against evidence. Existing changes without this artifact continue with their existing verification contract.

## Review and delivery

Evidence can be reviewed and triaged at planning, investigation, Build and other active decision points. For example, an adversarial review of a design or the first-Build alignment discussion can expose gaps before implementation. `triage` records the decisions; `resolve` routes accepted or varied findings to revision or other follow-up. The change retains its current stage until a follow-up changes it. If every finding is declined and no follow-up remains, work resumes at the interrupted decision point.

Implementation-review and committed-delivery findings follow the review lifecycle. When every finding in that scope is declined, the task plan is complete and no follow-up or review response remains, triage proceeds directly to verification; a scope originating at `complete` instead retains that status and returns to completion. Other dispositions follow the recorded resolution route.

`commit` records the implementation delivery and evidence according to project policy. `complete` stages implemented capability changes when applicable, records completion and performs or resumes the configured final delivery. Pending sections are reconciled when their work reaches the default branch. For branch-and-PR delivery, the first completion can release the current selection while the PR remains open: the primary worktree returns to main, while a linked worktree can detach at the current upstream main commit. Until `.completed.json` exists, the completed change can be activated and triaged regardless of the original PR state. Follow-up work uses a fresh branch and separate PR; its target is chosen according to the actual delivery dependency. After final closure, further work requires a separate change or bugfix.

Named `complete <change-name>` can finalise a merged PR without selecting that change, preserving another active selection and its work while updating the current checkout. Completion does not archive the change or create a separate archival commit. A complete change remains in the active collection until final delivery succeeds; the ignored `.completed.json` records that success. `sync` can finalise eligible merged deliveries, then archives terminal records and synchronises the change and capability collections. An archived change is immutable.

`session clean <change-name>` performs any needed local completion hand-off and releases the association without deleting the worktree. `session close <change-name>` performs that hand-off and removes a safely disposable linked worktree. `session new <change-name>` can reuse a suitable worktree, switch it to the new change branch and register the new association.

`cancel <change-name>` explicitly cancels active or paused work, cleans up related work and relationships, resets affected sidecars and leaves the cancelled record for `sync`.

## Pause and sidecars

A valid `.paused.json` suspends an active change or sidecar without changing its recorded status. Activation restores that status and continues its lifecycle. Pause and recovery are currently supported in the primary worktree; see the pause and activation skills for recovery and conflict handling.

The worktree-local `current-sidecars` registry is the authority for locally active bugfixes, refactors and docs sidecars. Without a selected change or release, at most one sidecar may be active. A sidecar's first Build creates any applicable reciprocal `with-related-change` relationship as historical delivery metadata; activation alone does not establish a relationship. Joint delivery validates the parent's declared, reciprocal sidecars, while separately delivered work retains its own lifecycle. When an associated docs sidecar is paused, its own pause data preserves its requirements and any acceptance scenarios for an independent restart.

`analyse`, `specle`, `list`, `status`, `summary` and `track` do not themselves advance lifecycle status. Individual change lock files remain after ordinary unlock. After archival, `sync` releases individual locks and removes obsolete files under exclusive changes and archive collection locks, including for local-only archival.
