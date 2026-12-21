# Spec lifecycle

Specle records each spec's kind and lifecycle status in its shared `status.json`. The authoritative workflow rules are in `.agents/policies/lifecycle.md` and the applicable managed skills. `specle status` reports the selected worktree context; `specle specs` lists active and queued records.

## Kinds

| Kind | Purpose | Selection and preparation |
| --- | --- | --- |
| `change` | Normal implementation work. | Selected; estimate, design where needed, tasks and capability distillation precede Build. |
| `release` | Version and release preparation. | Selected; requires a spec, minimal requirements and tasks. A capability proposal is not required. |
| `docs` | Requirements-led documentation work. | A named sidecar; requires a spec and requirements, but not a detailed task plan. |
| `bugfix` | Bounded defect correction. | A named sidecar; definition includes a test-first task plan. |
| `refactor` | Behaviour-preserving restructuring. | A named sidecar; definition includes invariants and an incremental task plan. |
| `spike` | Bounded investigation. | Selected investigation; it does not enter implementation Build. |

`define [<type>] <slug>` creates an unselected record; an omitted type means `change`. `activate` selects a normal change, release or spike, or registers a named bugfix, refactor or docs sidecar without replacing the current selection. Release procedures use project configuration and may reference an optional project-owned local release skill. Documentation work prioritises readability and uses applicable configured validation tools; rendering Markdown to PDF is one possible aid for manual review.

## Statuses and next actions

| Status | Meaning | Next action |
| --- | --- | --- |
| `defined` | A work artifact exists but work has not started. | `activate <spec-name>` when unselected. |
| `estimated` | Complexity has been assessed. | `design` or `tasks`. |
| `designed` | Technical design exists. | `tasks`. |
| `planned` | Required preparation is complete. | `distil` for ordinary selected change work; a selected release or active docs sidecar may proceed to Build. |
| `distilled` | Capability impact has been assessed. | `build` when selected. |
| `building` | Implementation is underway or requires verification. | `build`, then `verify`. |
| `spiking` | An investigation is active. | Continue the investigation; `complete` when finished. |
| `paused` | A spike is paused. | `activate` to resume; `syncspecs` can synchronise records. |
| `verified` | Verification passed. | `review`. |
| `approved` | Local review passed. | `commit`. |
| `committed` | Delivery evidence was recorded. | `complete`, or `triage <spec-name>` for feedback. |
| `review-findings` | Review findings require decisions. | `triage`. |
| `triaged` | Decisions are recorded and routes are ready. | `resolve`. |
| `complete` | Completion is recorded, while final delivery or archival may remain. | `complete` until final delivery succeeds, then `syncspecs`. |
| `cancelled` | Work ended without asserting delivery. | `syncspecs` when the record is still active. |

Normal change work generally follows `activate` → `estimate` → `design` when needed → `tasks` → `distil` → `build` → `verify` → `review` → `commit` → `complete`. Release and docs preparation uses the kind-specific requirements above. A first Build presents an alignment summary and obtains confirmation unless complete project automation policy disables that confirmation. Later corrective Build entries retain `first_build_at` and do not repeat the routine first-Build confirmation.

## Review and delivery

Review findings are triaged and accepted changes are routed through `resolve`. When every finding is declined and no follow-up or review response remains, triage proceeds directly to verification. Other dispositions follow the recorded resolution route.

`commit` records the implementation delivery and evidence according to project policy. `complete` applies the accepted capability proposal when applicable, records completion and performs or resumes the configured final delivery. It does not archive the spec or create a separate archival commit. A complete spec remains in the active collection until final delivery succeeds; the ignored `.completed.json` records that success. `syncspecs` then archives terminal records and synchronises the spec and capability collections. An archived spec is immutable.

`cancel <spec-name>` explicitly cancels active or paused work, cleans up related work and relationships, resets affected sidecars and leaves the cancelled record for `syncspecs`.

## Pause and sidecars

A valid `.paused.json` suspends an active change or sidecar without changing its recorded status. Activation restores that status and continues its lifecycle. Pause and recovery are currently supported in the primary worktree; see the pause and activation skills for recovery and conflict handling.

The worktree-local `current-sidecars` registry is the authority for locally active bugfixes, refactors and docs sidecars. Without a selected change or release, at most one sidecar may be active. A sidecar's first Build creates any applicable reciprocal `with-related-change` relationship as historical delivery metadata; activation alone does not establish a relationship. Joint delivery validates the parent's declared, reciprocal sidecars, while separately delivered work retains its own lifecycle. When an associated docs sidecar is paused, its own pause data preserves its requirements for an independent restart.

`analyse`, `specle`, `specs`, `status`, `summary` and `track` do not themselves advance lifecycle status. Individual spec lock files remain after ordinary unlock or archival; `syncspecs` cleans up obsolete files under collection locks.
