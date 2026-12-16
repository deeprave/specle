# Change lifecycle

This is the lifecycle implemented by Specle today. It is a reference for the workflow skills and the per-change state recorded in `.specle/specs/<name>/status.json` or `.specle/archive/<name>/status.json`; `.agents/policies/lifecycle.md` remains the authoritative package policy and project steering may refine it.

Local approval, delivery, and archival finalisation are distinct. After planning, `distil` prepares a per-spec capability proposal and records `distilled` before build; completion applies the final proposal before archival. `approved` records a passing local review or a spike ready for delivery; `commit` records the implementation commit and applicable delivery evidence and moves work to `committed`; the configured final delivery event may still be pending; `complete` records completion and archives the durable spec record on the same delivery path. For local branch delivery it archives on the recorded branch and merges into the configured local target; the upstream variant then pushes that target. For branch-and-PR delivery it records immutable PR identity on the original PR, requests auto-merge where permitted, and later synchronises after that PR merges. A `<delivery-branch>-complete` PR is recovery only when the original PR merged before archival delivery.

`cancel <spec-name>` cancels an explicitly named active or paused change without requiring activation. It preserves unrelated work, resets affected sidecars, removes related refs, branch, links and pause data, then archives the change.

Archival and ordinary lock release retain individual spec lock files. `syncspecs` removes obsolete files while holding exclusive collection locks and reports cleanup errors.

## Statuses

| Status | Meaning | Usual next workflow command |
| --- | --- | --- |
| `defined` | A work artifact exists but work has not begun. | `activate <spec-name>` for an unselected normal change, spike, bugfix, or refactor. |
| `estimated` | Complexity has been assessed. | `design` or `tasks` |
| `designed` | Technical design exists. | `tasks` |
| `planned` | Required preparation is complete. | `distil` when selected; `activate` when unselected |
| `distilled` | Capability impact has been assessed. | `build` when selected; `activate` when unselected |
| `building` | Implementation is in progress, incomplete, or awaiting verification after no-action triage. | `build`, then `verify` |
| `spiking` | A bounded investigation is active. | Continue investigating; `commit` pauses or delivers |
| `paused` | A spike is paused for later resumption or hand-off. | `complete` delivers progress records; `activate` resumes after delivery |
| `verified` | Current implementation and required quality gates passed. | `review` |
| `approved` | Local review passed or a spike investigation is ready; external delivery is not necessarily complete. | `commit` |
| `committed` | The implementation commit and applicable delivery evidence were recorded; final delivery or archival finalisation may remain. | `complete`, or named `triage` for external feedback |
| `review-findings` | Review has findings that need decisions. | `triage` |
| `triaged` | Every current finding has a recorded decision and routing is ready. | `resolve` |
| `complete` | Archival finalisation was recorded on the existing delivery path. | None; a named `complete <spec-name>` may later synchronise after the original or recovery PR merges. |
| `cancelled` | Work intentionally ended without asserting delivery. | None; the archived record is immutable. |

`review.status` is separate from lifecycle status. It is `pass` after local approval and `resolved` when every current finding has a terminal no-action disposition or completed follow-up. When every finding is declined and no follow-up or review response remains, triage records the outcome and proceeds directly to verification. Other no-action outcomes continue through resolve, which returns local work to `approved` or previously submitted work to `committed`; neither outcome alone completes delivery.

## Workflow-command transitions

| Workflow command | Status transition |
| --- | --- |
| `define` | Creates an unselected change, bugfix, or refactor as `defined`, reports its concise summary, and does not select, register, plan, or commence it. |
| `activate` | The sole workflow writer of ignored local `current-change`. It selects a resumable normal change or spike; for normal work it explains the change and obtains any confirmation required by the project automation policy before estimate → design for M/L/XL → tasks → distil. It prepares and builds a named bugfix or refactor without changing the normal selection. |
| `estimate` | Marks the selected target `estimated`; selected S-sized normal work continues to tasks and M/L/XL work continues to design then tasks, while a named unselected target writes only its advisory estimate and remains unselected. |
| `design` | Marks the selected normal change `designed`; a named unselected target writes only its design and remains unselected. |
| `tasks` | Requires a design for M/L/XL work; S-sized work may skip it. Marks the selected normal change `planned`; a named unselected target writes only its task plan and remains unselected. |
| `build` | On first Build entry, presents an alignment summary and obtains confirmation unless a complete decision-gated policy disables it. A valid `first_build_at` allows corrective re-entry without repeating that confirmation. It marks the selected normal change `building` while completing its tasks. A named committed normal target or abbreviated bugfix/refactor may be built in place without replacing the local selection. |
| `verify` | Sets a passing target `verified`; a failed target is `building`. A named committed normal target or unselected abbreviated target changes only its own record. |
| `review` | On approval, sets the selected target `approved` with next `commit`. On findings, sets the selected target `review-findings`. |
| `commit` | Applies the selected delivery model, records the implementation commit, applicable delivery evidence and `updated_at`, and moves every delivered member to `committed`. A normal parent may include only sidecars it declares with concurrent delivery and that reciprocally agree and are ready; it never infers them from a reverse scan. |
| `complete` | Removes the delivered parent and eligible reciprocal sidecars from matching explicit dependency arrays in other active records, generates the parent summary, writes `complete` and `archived_at`, then performs recoverable archival finalisation. For PR delivery it also records immutable `delivery.completion` PR identity and pushes this mutation to the original PR and requests auto-merge; only an original PR already merged before archival delivery creates a recovery PR. A later `complete` synchronises after merge. Direct delivery writes no completion object, pushes the archival finalisation, and clears the matching selector. Local branch delivery writes no PR completion evidence, commits the archive on the delivery branch, and merges into the configured target; its upstream variant then pushes the target. |
| `cancel` | Cancels an active or paused target, cleaning up its work, refs, branch and links and resetting associated sidecars before archival. |
| `triage` | Records decisions and, when every finding is declined with no remaining actions and tasks are complete, continues directly to `verify`. Other fully decided active targets become `triaged`. Archived records are immutable and do not enter triage. |
| `resolve` | Reconciles previously dispatched accepted work, then dispatches any pending accepted follow-up. It reports `resolve <target>` as the later reconciliation step for incomplete follow-ups. A local no-action outcome returns to `approved`; a previously committed no-action outcome returns to `committed`. |
| `revise` | Reconciles accepted feedback. A selected pre-build normal change returns to `defined` and resumes at estimate without repeating activation; a revised sidecar returns to `planned` and distils. Archived records are immutable; a later defect requires independent work. |
| `bugfix` / `refactor` | Prepare the named abbreviated contract and invoke `distil` before named `build`; preparation-only calls do not execute tasks. |
| Spike investigation | `define` creates an unselected brief, `estimate` sizes the investigation, and `activate` conducts it and records findings, the outcome, and the disposition of experiments. |

`analyse`, `specle`, `specs`, `status`, `summary`, and `track` do not themselves transition lifecycle status. `specs` inventories pending and dependency-context work, while `status` reports the selected active or archived change and compact local worktree state. `summary` requires a completed target but does not alter it.

## Transition audit

Every non-terminal state has an owning workflow command and a valid next transition. `complete` and `cancelled` are terminal states with distinct meanings.

| State | Valid exit or terminal outcome | Audit result |
| --- | --- | --- |
| `defined` | `activate <spec-name>` commences an unselected normal change, spike, bugfix, or refactor. | Has an exit. |
| `estimated` | `design` or, for sufficiently small understood work, `tasks`. | Has an exit. |
| `designed` | `tasks`. | Has an exit. |
| `planned` | `distil` for selected work or named `activate` when unselected. | Has an exit. |
| `distilled` | `build` for selected work or named `activate` when unselected. | Has an exit. |
| `building` | Further build work or `verify`. | Has an exit. |
| `spiking` | Continue the investigation; `commit` pauses it or records its final disposition. | Has an exit. |
| `verified` | `review` either approves or creates review findings. | Has an exit. |
| `approved` | `commit` applies the selected delivery policy. | Has an exit. |
| `committed` | `complete` archives delivery, or named `triage` handles external feedback. | Has an exit. |
| `review-findings` | `triage` records decisions and proceeds to verification when every finding is declined and no action remains. | Has an exit. |
| `triaged` | `resolve` dispatches pending actions, waits for incomplete follow-ups, creates unselected independent work where required, restores a local no-action result to `approved`, or restores a submitted no-action result to `committed`. | Has an exit; no-action review and hand-off do not bypass delivery. |
| `complete` | Terminal. A later named `complete` may resume an outstanding local merge or push, or inspect the original or recovery PR and synchronise after merge. | Intentional terminal state. |
| `cancelled` | Terminal. | Intentional terminal state; it does not assert delivery. |

## Current flows

### Active normal work

```mermaid
flowchart TB
  unselected_defined[unselected defined] -->|activate| defined
  defined -->|estimate| estimated
  estimated -->|design for M/L/XL| designed
  estimated -->|tasks for S| planned
  designed -->|tasks| planned
  planned -->|distil| distilled
  distilled -->|build| building
  building -->|build| building
  building -->|verify passes| verified
  building -->|verify fails| building
  verified -->|review approves| approved
  approved -->|commit: implementation recorded| committed
  committed -->|complete: archival finalisation on delivery path| complete
  committed -->|external feedback| review_findings
  committed -->|triage: all declined, no action| building
  verified -->|review finds issues| review_findings[review-findings]
  review_findings -->|triage: all declined, no action| building
  review_findings -->|triage: other decisions| triaged
  triaged -->|resolve: revise| planned
  triaged -->|resolve: accepted follow-up is incomplete| waiting[triaged: waiting for follow-up]
  waiting -->|resolve after follow-up| planned
  triaged -->|resolve: local all no-action| approved
  triaged -->|resolve: external all no-action| committed
  triaged -->|resolve: independent hand-off after local review| approved
  triaged -->|resolve: independent hand-off after external feedback| committed
  triaged -.->|creates unselected normal work| unselected_defined[defined: independent change]
```

Branch-and-PR archival finalisation stays on the original delivery PR and is pushed before final merge, so the state graph needs no second completion command. If that PR was already merged before archival delivery, completion stops its normal path and uses a recoverable `<delivery-branch>-complete` PR instead. Completion requires the checkout to be on the current original or recovery phase branch; it reports a mismatch rather than switching or stashing automatically.

### Local branch delivery

A project may select local branch delivery without a pull request. `commit` records the local implementation branch and commit. `complete` archives and commits finalisation on that branch, switches to the configured target and performs a normal Git merge. If tracked work obstructs the switch or merge, it stops and leaves the work untouched for the user to handle. Conflicts remain in Git for the user to resolve.

A separate local-branch-with-upstream model pushes the merged target after the local merge. A failed push leaves the selector in place; an explicit `complete` resumption verifies the recorded archival commit is already in the target before retrying the missing push. It does not re-merge, rewrite archived records, force operations or automatically delete branches. The local model clears the matching selector after the merge; the upstream variant clears it after the push.

### Unselected abbreviated work: bugfix or refactor

```mermaid
flowchart TB
  requested -->|define bugfix or refactor| defined
  defined -->|activate prepares prerequisites| planned
  requested -->|bugfix or refactor prepares| planned
  planned -->|distil| distilled
  distilled -->|named build| building
  building -->|named verify passes| verified
  building -->|named verify fails| building
  verified -->|named review approves| approved
  approved -->|named commit: implementation recorded| committed
  committed -->|named complete: archival finalisation| complete
  committed -->|external feedback| review_findings
  committed -->|triage: all declined, no action| building
  verified -->|named review finds issues| review_findings[review-findings]
  review_findings -->|triage: all declined, no action| building
  review_findings -->|triage: other decisions| triaged
  triaged -->|resolve: revise| planned
  triaged -->|resolve: accepted follow-up is incomplete| waiting[triaged: waiting for follow-up]
  waiting -->|resolve after follow-up| planned
  triaged -->|resolve: local all no-action| approved
  triaged -->|resolve: external all no-action| committed
  triaged -->|resolve: independent hand-off after local review| approved
  triaged -->|resolve: independent hand-off after external feedback| committed
  triaged -.->|creates unselected normal work| unselected_defined[defined: independent change]
```

### Active spike

```mermaid
flowchart TB
  defined -->|activate| spiking
  spiking -->|commit pauses progress| paused
  paused -->|complete delivers progress records| paused
  paused -->|activate resumes after progress reaches main| spiking
  spiking -->|commit confirms final outcome| approved
  approved -->|commit delivers records| committed
  committed -->|complete archives records| complete
```

Resolve preserves `.specle/current-change` for every explicitly named non-selected target. `complete` archives a branch-delivery target on its original open PR and retains its selector until a later `complete` confirms that PR merged and synchronises the delivery branch. External feedback is settled through the normal committed-work triage loop before archival finalisation. Once archived, the record is immutable; a later defect requires independent work.

At any active status, `cancel <spec-name>` is available as an explicit alternative. It never infers the target from the selector. Inspect worktree content and ask the user to resolve ambiguous ownership before removing related work; preserve unrelated work.

## Concurrent sidecars

Concurrent bugfixes and refactors are explicit, reciprocal delivery members rather than inferred work. The parent `status.json` names each sidecar with `type: "bugfix"` or `"refactor"` and `delivery: "with-related-change"`; the sidecar names the parent with `type: "origin"` and the same delivery value. Creation records both sides together. For joint delivery the parent is the candidate source and each included sidecar must have exactly one matching reciprocal active record in the required lifecycle state. Unready or separately delivered work remains active. A missing, mismatched, or duplicate relationship is reported. Sidecars delivered together retain their links when completed together. A separately delivered committed item can complete independently; completion removes matching links from the completed item and surviving active siblings without auditing the code the user chose to deliver.

## Worktree-local sidecar activity

The Git-ignored `.specle/current-sidecars` registry lists sidecars actively commenced in this worktree. It does not replace durable state or establish a delivery relationship. Activation automatically links eligible concurrent work in either activation order. Completion and an explicit local stop remove the appropriate registry entries; status and specs report stale entries without silently repairing them.

## Managed skill names

Python code represents packaged Specle skill names in `ManagedSkill`; package inventory validation reports names missing from or unexpected in that enum. When adding, removing or renaming a managed skill, update the enum, packaged directory and frontmatter, dependent skill references, and generated indexes together. Existing user-owned skills remain outside the packaged inventory check.
