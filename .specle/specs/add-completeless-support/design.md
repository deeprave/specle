# Design: Add completeless delivery support

## Overview

Reuse `committed` as the durable active implementation-delivery state. Do not create a `delivered` state or migrate existing records. `commit` records implementation evidence but deliberately does not merge or request auto-merge, because external review and further commits can still occur.

```text
approved ── commit ──► committed (active, reviewable)
                            │
                            ├─ complete: determine final-delivery state by model;
                            │            for a mergeable request, ask before merge;
                            │            on confirmed final delivery, verify capability digest,
                            │            reconcile capabilities and dependencies;
                            │            release selection and synchronise the default branch
                            │
                            ├─ activate: reinstate only an open request's recorded branch
                            │
                            └─ archive (non-current only):
                                 open request -> error
                                 closed unmerged request -> confirmed, resumable cancel transfer
                                 confirmed final delivery -> local terminal complete archive
                                                              └─ syncspecs delivers inventory
```

`complete` is operational, not a default terminal lifecycle transition. Normal completion retains `committed`; archive is the only operation that makes an immutable terminal `complete` record. A legacy project preference optionally chains complete to archive and then syncspecs after the safe complete phase.

## Delivery evidence

Delivery evidence is a structured repository map, rather than one mutable branch or request field. Each repository identity is the binding key and contains newest-first histories for the branches, requests, and commits associated with that repository. A corrective commit records new evidence without erasing valid earlier entries. A spec can contain several repository entries.

Every consumer selects a repository entry before selecting the relevant newest evidence item for the requested operation. It validates repository identity, branch names, provider request identities, and commit identifiers at its boundary; values pass to Git and provider clients as separate arguments or structured parameters, never embedded in shell commands. Missing, malformed, ambiguous, or unsupported evidence fails closed with an actionable diagnostic.

The request-aware model evaluates the selected request's open, closed-unmerged, or merged state through the configured provider integration. The other supported delivery models evaluate their recorded evidence differently:

- Local-only delivery treats the recorded implementation commit as its final delivery evidence.
- Local branch delivery requires the recorded commit to be incorporated into the configured local target.
- Local branch with upstream requires that target incorporation and its configured upstream delivery evidence.
- Direct shared-upstream delivery requires the recorded commit to be confirmed on the configured delivery branch.

Unavailable provider access, authentication, authority, or request identity is a distinct state, never a substitute for evidence. A manual continuation requires both project policy and explicit user direction.

## Architecture

1. Retain `ChangeStatus.COMMITTED`, existing schema values, committed correction routes, and sidecar matching rules. Update policies and skills to define committed as the normal post-push endpoint rather than a mandatory pre-archive phase.
2. Replace singular delivery fields with a backward-compatible normalisation path to repository-scoped evidence stacks. All record writers append or promote evidence consistently; all readers render the relevant current item without discarding history.
3. Refactor `complete` into a final-delivery inspection and worktree-release workflow. It uses the delivery model's recorded evidence, requests explicit authority only when an eligible request can be merged, and never enables auto-merge. It clears the matching selector only after safely reaching the configured default branch and performing the permitted upstream update. Dirty or otherwise obstructed worktree state stops the release without stashing or data loss.
4. On confirmed final delivery, `complete` verifies the current distillation digest before applying `capabilities.md` to the capability ledger and only then removes matching explicit dependencies. `distil` is the sole writer of `capabilities.md` and writes the proposal/input digest. A mismatch stops without changing capabilities or dependencies and directs to revise and the normal planning replay. This change does not design capability action ordering or conflict recovery; that belongs to `refactor-specle-validate`.
5. Add a per-spec `capability-merge.json` artifact with the latest successful proposal digest, timestamp, and affected capability identities. Add a compact `capability_merge` summary to `status.json` containing the current proposal digest, applied digest, state, and applied timestamp. A repeated complete with a matching applied digest is idempotent.
6. Add managed installed and blueprint `archive` skills and index entries. Archive selects only non-current committed records and determines eligibility from model-specific evidence. An open request is an error; a closed-unmerged request asks confirmation then hands off resumably to `cancel`; confirmed final delivery moves to an immutable terminal archive locally. It neither switches branches nor commits or pushes inventory material.
7. Retain `syncspecs` as the sole inventory delivery workflow. It delivers local archive moves and capability changes in batches through the configured project model; archive does not duplicate its branch or request logic.
8. Update activation to recognise an explicitly named committed record with an open request. It safely reinstates the selected repository's recorded branch and selector to permit triage or corrective work. A merged request is not reopenable and directs the user to archive or a new spec.
9. Update onboarding and project delivery configuration with the legacy automatic-archive preference. Missing configuration means opt-out and emits migration guidance. When enabled, complete calls archive and then syncspecs after its normal final-delivery and release phase.
10. Update lifecycle next-action routing: selected committed maps to complete; non-current open-request committed work maps to activate or complete; non-current committed work with confirmed final delivery maps to archive. Keep historic complete and cancelled records terminal and active inventory filtering unchanged.

Spec-operation coordination is intentionally deferred to `add-spec-lock-protocol`; this design neither specifies nor assumes its locking mechanism. Both `.agents/` installed material and `src/specle/blueprints/` change together. The Python CLI remains asynchronous and uses the existing AnyIO filesystem and process boundaries.

## API / data

- `status.json.status` continues to use `committed`; no `delivered` enum or schema value is introduced.
- Delivery evidence is repository-scoped. Every repository holds newest-first branch, request, and commit histories; legacy singular data normalises into one repository entry without losing meaning.
- `status.json.capability_merge` is a compact summary of proposal digest, applied digest, merge state, and applied timestamp. It is a status summary, not a history log.
- `capability-merge.json` is a per-spec latest-only ledger containing the successful proposal digest, application time, and affected capability identities/actions. It is overwritten only after a successful reconciliation.
- The project delivery configuration gains an explicit legacy automatic-archive preference. Missing means opt-out with migration guidance.
- `archive` is an agent workflow command and skill, not a new mutable `specle` CLI subcommand. Existing `specle specs` serialisation retains its shape and derives next actions from evidenced delivery state.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Evidence is malformed, ambiguous, or unsupported | Stop without mutation and identify the repository and field requiring correction. |
| Provider state or authority is unavailable | Report unavailable state; do not infer mergeability or proceed manually without policy and user authority. |
| Complete cannot safely return to the default branch | Preserve selection and branch; report the obstruction without stashing, reset, or force operations. |
| Request is open but not mergeable | Complete releases the spec when safe but does not merge, apply capabilities, or remove dependencies. |
| Final delivery is confirmed | Complete verifies the digest, then reconciles capabilities and dependencies once before releasing the selector and worktree. |
| Capability digest differs | Preserve capability files, ledger state, and dependencies; stop and require revise followed by normal planning replay. |
| Reopen requested for a merged request | Reject reopening and direct to archive or a new spec. |
| Archive targets current or open-request work | Stop without mutation. |
| Archive sees closed unmerged work | Ask for cancellation confirmation; on confirmation transfer resumably to cancel and report its next required decision. |
| Syncspecs cannot deliver local archive inventory | Preserve local archive state and use syncspecs' existing retry path. |

## Report/output rendering

```text
name                       kind    status     next_action
release-notes              change  committed  archive
fix-published-request      change  committed  activate
add-completeless-support   change  committed  complete
```

`status` reports the selected record's committed state and repository-scoped delivery evidence without claiming final delivery unless confirmed. Inventory reports `complete` for a selected committed record, `activate` or `complete` for an open non-current request, and `archive` only for non-current committed work with confirmed final delivery.

## Capability impact

- **MODIFIED `workflow`** — committed becomes a normal resumable endpoint; complete releases work without mandatory archival.
- **MODIFIED `delivery`** — repository-scoped evidence stacks, model-specific final-delivery checking, user-authorised merge, digest-guarded capability reconciliation, explicit archive, cancellation routing, and syncspecs ownership are separated.
- **MODIFIED `inventory`** — committed records remain visible with evidence-aware next actions.
- **MODIFIED `sidecars`** — committed sidecars retain matching delivery evidence through completion and archive decisions.
- **MODIFIED `project-quality`** — onboarding and migration guidance expose the breaking workflow default.

## Test strategy

- Cover unchanged enums and schema, committed lifecycle correction routes, and legacy active and archived records.
- Cover repository-scoped newest-first evidence normalisation, multiple repositories, multiple entries per repository, corrective delivery preservation, malformed evidence rejection, and argument-safe provider and Git calls.
- Cover complete for local-only, local branch, upstream branch, direct upstream, mergeable-open, blocked-open, merged, unavailable-integration, and dirty-worktree states; assert no auto-merge, safe selector cleanup, branch synchronisation, and final-delivery-only dependency removal.
- Cover distil's sole ownership of `capabilities.md`, proposal/input digest recording, matching idempotence, mismatch stop-and-revise behaviour, artifact and summary preservation, and no dependency removal on mismatch.
- Cover open-request activation, merged-request rejection, corrective committed delivery, sidecars, and text, JSON, CSV, and Markdown status and inventory routing.
- Cover selected and open-request archive rejection, confirmation-gated closed-unmerged resumable cancellation transfer, confirmed-final-delivery local archive, bulk eligibility selection, retries, immutable archives, and syncspecs hand-off.
- Cover onboarding default and migration guidance and explicit legacy automatic archival through archive plus syncspecs.
- Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, and `uv run specle validate . --verbose`.
