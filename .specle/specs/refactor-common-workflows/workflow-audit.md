# Skills audit: common workflows

## Audit coverage

Inspected all 29 distributed blueprint skills and their installed counterparts. Their installed copies match their blueprints. Also inspected the two installed project-only skills, `changelog` and `release`; these are not packaged skills and their project-specific behavior must not leak into distributable workflows. The analysis groups procedures by meaning as well as exact repeated text. Counts refer to skills containing the identified text or subject, not a commitment to extract every mention.

## Proposed reusable workflow candidates

| Candidate | Evidence | Scope and distinctions to preserve |
| --- | --- | --- |
| Resolve shared and local paths | The same control-path instruction occurs in 21 distributed skills and project-local `changelog`; see `policies/control-paths.md`. Other skills also address `.specle` records without that instruction. | Resolve with `specle paths`, distinguish the control directory from local selectors, and use the returned paths. Audit every record-using skill, not just the exact-match set. Keep path and session ownership invariants in policy. |
| Coordinate a bounded operation | 27 distributed skills and both project-only skills have short-lock sections; `activate`, `cancel` and `pause-spec` repeat the selector lock procedure. | Acquire the complete spec and collection set, reread, release before interaction or long work, and reacquire the whole set when it changes. Callers must supply the correct named specs, collections, mode, lifetime and operation-specific stop conditions; locking is not a reservation or rollback. |
| Check or acquire a reservation | `activate`, `cancel`, `complete`, `pause-spec`, `session` and `syncspecs` refer to reservation ownership and operation-specific checks. | Consolidate the common check, locked reread and user-directed takeover sequence where applicable. Preserve different acquisition, pause retention, release and archival boundaries; do not replace session identities with worktree identities. |
| Resolve a target and local selection | Selection is referenced throughout the skills. `define`, `estimate`, `design`, `tasks`, `explain`, `revise`, `verify`, `review` and `summary` each identify a named or selected target with different eligibility rules. | Share the mechanics of resolving active or archived records and reading the local selector only if caller-supplied constraints preserve each skill's lifecycle, archived-record, explicit-name and selection rules. Do not silently select or mutate a target. |
| Record and reconcile lifecycle milestones | `activate`, `bugfix`, `refactor`, `build`, `commit` and `cancel` use the context milestone guidance at different transitions. | Share the check-before, record-after, deduplication and optional-context behavior, parameterized by event and evidence. Activation, delivery and archival identities and timing are different and must remain explicit. |
| Prepare an abbreviated sidecar | `bugfix` and `refactor` duplicate the preparation-only hand-off, explicit joint-delivery handling, initial status/registry handling and `distil`/`build` hand-off. `activate` invokes those paths. | Share only common mechanics; keep bug reproduction and regression evidence separate from refactor invariants and baseline evidence. Preserve the active-sidecar limit, first-build boundary, local selection and explicit relationship rules. |
| Apply confirmation and continuation policy | `activate`/`explain`, `build`, and `estimate`/`design`/`tasks`/`distil` repeat confirmation or continuation checks. | Candidate for a parameterized preflight and hand-off workflow. Post-activation, first-build and pre-commit choices are independent; material decisions and external delivery authority remain separate. Preparation-only returns must not advance or invoke a later stage. |
| Inspect and update capability proposals | `design`, `distil` and `complete` each snapshot or compare shared capability records under locks. | Investigate a shared snapshot/revalidation procedure while retaining distinct design, proposal and completion duties; never hold locks through conflict discussion or apply a proposal during planning. |
| Coordinate review follow-up | `review`, `triage` and `resolve` share findings, decision and follow-up evidence, with `commit`/`complete` consuming its outcome. | Investigate common snapshot, source identity and reread mechanics, but keep independent review, sequential user decisions, dispatch, reply timing and explicit thread-resolution choices distinct. |

## Repeated constructs requiring classification

- `define`, `estimate`, `design`, `tasks` and `revise` repeat change-independence rules. These are invariants, so a policy reference may be more appropriate than an executable workflow.
- `define`, `bugfix` and `refactor` repeat spec-name rules. Treat the rules as an authoritative policy or existing CLI contract; do not create a competing validation implementation.
- Eleven distributed skills repeat the instruction to consult lifecycle front matter before a transition. The invariant may belong in policy; a workflow is useful only if it supplies an actual reusable procedure.
- `commit`, `complete`, `syncspecs` and project-local `release`/`changelog` contain Git, PR, external-write and recovery steps. They share concepts but have different targets, authority and failure rules; do not merge them without a demonstrably common bounded procedure.
- Pause and resume spans `activate` and `pause-spec`, with cancellation and detached-sidecar interactions. It is a possible focused recovery workflow, but must preserve the parent-owned ref, sidecar independence, user-directed conflicts and distinct pause versus resume phases.

## Distribution and validation observations

`scan_managed_inventory` in `src/specle/inventory.py` currently discovers managed skills and policies, and `src/specle/update.py` plans version-based changes to those resources. The packaged root currently requires skills and policies. Managed workflow documents therefore need explicit discovery, packaging, initialization, update, ownership and reference-validation design if they are to be installed by the CLI. Preserve unmanaged/project-owned files, conflict and dry-run behavior, and release-time document versioning. `fix-specle-update` addresses installed-tool self-update and is independent of this distribution work.

## Scope decisions for design

Choose the final workflow set and logical reference syntax after reviewing the candidates. A policy should define resolution; the references are agent-interpreted Specle guidance, not a built-in Codex resolver. Decide how project-only skills may consume common workflows without distributing project-specific behavior. Preserve the existing skill entry points and avoid creating workflows that contain only one instruction.

## Per-skill coverage

Tags indicate subjects encountered in the audit, not a promise that every occurrence will be extracted.

| Skill | Inventory | Candidate subjects |
| --- | --- | --- |
| `activate` | distributed | paths, locks, reservations, lifecycle, sidecar preparation, milestones, review records |
| `analyse` | distributed | locks |
| `bugfix` | distributed | paths, locks, lifecycle, sidecar preparation, milestones |
| `build` | distributed | paths, locks, lifecycle, milestones, review records |
| `cancel` | distributed | paths, locks, reservations, lifecycle, milestones, review records, delivery |
| `changelog` | project-only | paths, locks |
| `commit` | distributed | locks, lifecycle, milestones, delivery |
| `complete` | distributed | paths, locks, reservations, review records, delivery |
| `convert-sdd` | distributed | paths, locks |
| `define` | distributed | paths, locks, lifecycle |
| `design` | distributed | paths, locks, lifecycle, sidecar preparation |
| `distil` | distributed | paths, locks, sidecar preparation |
| `estimate` | distributed | paths, locks, lifecycle, sidecar preparation |
| `explain` | distributed | paths, locks |
| `onboard` | distributed | paths, delivery |
| `pause-spec` | distributed | paths, locks, reservations |
| `refactor` | distributed | paths, locks, lifecycle, sidecar preparation, milestones |
| `release` | project-only | locks, delivery |
| `resolve` | distributed | locks, lifecycle, review records, delivery |
| `review` | distributed | paths, locks, lifecycle, review records |
| `revise` | distributed | locks, lifecycle |
| `session` | distributed | paths, locks, reservations |
| `specle` | distributed | review records |
| `specs` | distributed | paths, locks |
| `status` | distributed | paths, locks, milestones |
| `summary` | distributed | locks |
| `syncspecs` | distributed | paths, locks, reservations, delivery |
| `tasks` | distributed | paths, locks, lifecycle, sidecar preparation |
| `track` | distributed | paths, locks |
| `triage` | distributed | locks, lifecycle, review records |
| `verify` | distributed | locks, lifecycle |

## Extraction decisions

Shared workflows cover control-directory resolution, bounded operation locks, reservation checks, target selection, milestone reconciliation, sidecar preparation and capability snapshots. Callers retain their own eligibility, evidence, lock sets and lifecycle boundaries. Name validity, change independence and lifecycle transition requirements are policy rules.

The confirmation gates and review follow-up stages have different decision, authority and timing requirements. Their existing policies and skill-specific instructions remain authoritative; no generic workflow merges those distinct decisions. Git delivery and pause/resume recovery likewise retain their operation-specific procedures.
