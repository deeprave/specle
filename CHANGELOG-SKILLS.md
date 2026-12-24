# Skills changelog

Managed skill and policy versions identify the release in which each document last changed. Version numbers are updated during the release workflow, so changes awaiting release retain their previous versions.

## Current skill versions

| Skill name | Previous name | Version | Description |
| --- | --- | --- | --- |
| `activate` | — | **1.1.0** | Commence a named change and its appropriate workflow. |
| `analyse` | — | 1.0.0 | Inspect a codebase for guidance drift, debt and risk. |
| `bugfix` | — | **1.1.0** | Address a bounded defect through an abbreviated workflow. |
| `build` | — | **1.1.0** | Implement planned change tasks. |
| `cancel` | — | **1.1.0** | Archive an active change without claiming delivery. |
| `commit` | — | **1.1.0** | Deliver approved work according to project policy. |
| `complete` | — | **1.1.0** | Finalise or resume archival delivery. |
| `convert` | `convert-sdd` | **1.1.0** | Convert an existing SDD system into Specle. |
| `define` | — | 1.0.0 | Create or refine an unselected work definition. |
| `design` | — | 1.0.0 | Design a normal change's implementation. |
| `distil` | — | 1.0.0 | Propose capability changes from planning documents. |
| `estimate` | — | 1.0.0 | Assess complexity and planning depth. |
| `explain` | — | 1.0.0 | Explain a change's intent and lifecycle state. |
| `indie-review` | — | 1.0.0 | Coordinate independent CLI reviews and collate their findings. |
| `list` | `changelist` (previously `specs`) | 1.0.0 | List active and pending changes with next stages. |
| `onboard` | — | 1.0.0 | Establish or refresh project guidance. |
| `pause` | `pause-spec` | 1.1.0 | Suspend active work for later recovery. |
| `refactor` | — | **1.1.0** | Restructure code while preserving behaviour. |
| `resolve` | — | **1.1.0** | Dispatch accepted review decisions. |
| `review` | — | **1.1.0** | Independently assess a verified implementation. |
| `revise` | — | 1.0.0 | Reconcile accepted feedback into a change and its plan. |
| `session` | — | 1.0.0 | Start, list and clean up independent worktrees and sessions. |
| `specle` | — | 1.0.0 | Describe the installed workflow and skill inventory. |
| `status` | — | **1.1.0** | Report the current change and worktree state. |
| `summary` | — | 1.0.0 | Summarise completed work for people. |
| `sync` | `syncspecs` | **1.1.0** | Synchronise pending change inventory records. |
| `tasks` | — | 1.0.0 | Prepare or reconcile a change's task plan. |
| `track` | — | 1.0.0 | Link work to the configured tracker. |
| `triage` | — | 1.0.0 | Consolidate review findings into decisions. |
| `verify` | — | 1.0.0 | Check an implementation against its change and quality gates. |

## Changelog

### 1.1.0

- `activate` now records the first activation milestone for normal changes, sidecars and spikes without duplicating it on resume.
- `bugfix` now records a sidecar's first activation before handing it to planning and build.
- `build` now establishes the first activation milestone when explicitly starting a sidecar.
- `cancel` now records cancellation milestones and can reconcile a missing milestone on an archival retry.
- `commit` now records a delivery milestone only when new delivery evidence is established.
- `complete` now preserves user-owned `references/` material and records archival milestones without reconstructing archived records.
- `convert-sdd` was added to guide safe, user-approved conversion from supported or unknown SDD systems into Specle records.
- `refactor` now records a sidecar's first activation before handing it to planning and build.
- `release` now derives a proposed version from published origin tags, maps changed managed documents to that release, and prepares release documentation before branch preflight.
- `resolve` now keeps PR-thread reply and resolution state outside durable review findings while replying only after applicable follow-up delivery.
- `review` now consistently records review entries as `items`, aligning its guidance with the durable review record.
- `status` now provides abbreviated output by default, with named or all optional context sections on request.
- `syncspecs` now preserves whole spec directories, including user-owned `references/` material, during inventory delivery.

### 1.0.0

- Base skills added
