# Short operation lock audit

This audit covers every installed skill. Locks protect bounded worktree-local operations; they do not reserve a spec for a lifecycle or coordinate separate worktrees. Capability collection reads use the currently available exclusive option. The session registry and long-lived reservations are separate.

| Skill | Short-lock boundary |
| --- | --- |
| `activate` | Lock the named active spec and any related spec records needed for each bounded activation or resume update; use `--archive` when checking archived records. |
| `adversarial` | When reviewing live Specle records, take the relevant spec or collection locks only long enough to obtain a coherent snapshot; release them before analysis or delegation. |
| `analyse` | Lock the selected spec while taking the current-state snapshot. |
| `bugfix` | Lock a new or existing named spec for its creation or updates; lock all related named specs for relationship updates and use `--archive` for archived-name checks. |
| `build` | Lock the target and affected related specs for each bounded lifecycle, task or relationship update; use `--capability` while snapshotting capability records. Never hold these locks during implementation or tests. |
| `cancel` | Lock the affected specs and appropriate `--specs` and `--archive` collections for coordinated cleanup and archival mutations. |
| `changelog` | Use `--archive` to snapshot the completed archived record and summary before publishing. |
| `commit` | Lock the target and all delivered related specs for bounded delivery-evidence and lifecycle updates. Release locks before confirmation, Git delivery, external calls or waiting. |
| `complete` | Lock `--specs --archive` and include `--capability` when applying capability proposals; protect each bounded archival and relationship update. |
| `convert-sdd` | For each bounded import snapshot or write, request the affected collections with `--specs`, `--archive`, and `--capability` as applicable. Do not hold locks during source investigation or user decisions. |
| `define` | Use `--specs --archive` for the bounded active and archived inventory snapshot when checking for overlaps; release before discussing the results. For creation, lock the new spec with `--archive`, then reread both exact active and archived paths before creating it. Lock the existing target and any related spec records together for bounded refinement or other updates, and use `--capability` when snapshotting current capabilities. |
| `design` | Lock the target spec and use `--capability` to snapshot relevant capability records; reacquire the target before writing the design or status. |
| `distil` | Lock the target spec and `--capability` for the bounded capability snapshot and proposal or status update. |
| `estimate` | Lock the target spec for bounded record reads and estimate or status writes. |
| `explain` | Lock the named active spec for its snapshot, or use `--archive` for an archived target; release before discussion. |
| `onboard` | No spec, archive or capability operation in this skill; its own project guidance or skill index is outside this lock scope. |
| `pause-spec` | Lock the target and all affected sidecar specs for bounded pause record, registry-related spec and relationship updates; release before decisions and long Git operations. |
| `refactor` | Lock a new or existing named spec for creation or updates; lock all related named specs for relationship updates and use `--archive` for archived-name checks. |
| `release` | Use `--specs --archive` for the bounded active and archived name check and record creation; release before user decisions or invoking lifecycle skills. |
| `resolve` | Lock the target spec for bounded findings, dispatch and lifecycle record updates; release before invoking a downstream workflow or external integration. |
| `review` | Lock the target spec for bounded snapshots and findings or status updates; release before delegating review and reacquire and reread before recording results. |
| `revise` | Lock the target spec for bounded planning artifact and status updates; lock any additional affected spec records together. |
| `session` | Lock the named local active spec while snapshotting its local definition and requirements. Session-registry operations use their own separate registry lock. |
| `specle` | No spec, archive or capability operation in this skill; its own project guidance or skill index is outside this lock scope. |
| `specs` | Use `--specs --archive` while taking a bounded inventory snapshot, including dependency and archived-name checks. |
| `status` | Lock the selected and registered active specs together for the bounded status snapshot; include `--archive` when consulting an archived target. |
| `summary` | Lock the named active spec, or `--archive` for an archived target, for bounded artifact reads and summary writes. |
| `syncspecs` | Use `--specs --archive --capability` for a bounded preview or preflight inventory snapshot, releasing before reporting or user decisions. Reacquire all three for the inventory commit and obsolete spec-lock cleanup as described below. |
| `tasks` | Lock the target spec for bounded plan and status reads or updates. |
| `track` | Lock the target spec for bounded tracker-link and status reads or updates; release before user interaction or external source and destination calls. |
| `triage` | Lock the target spec for bounded review-findings and status reads or writes; release before each user decision and reread after reacquisition. |
| `verify` | Lock the target spec for bounded artifact snapshots and verification or status updates; release during tests and external checks, then reacquire and reread before recording results. |

Installed and distributed skills receive matching guidance where a blueprint exists. `adversarial`, `changelog`, and `release` are local-only skills. The `specle capability` CLI reader and other direct CLI operations are not skills and require a separate CLI audit; skill instructions do not automatically lock direct commands.
