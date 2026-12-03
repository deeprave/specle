---
specle_managed: true
specle_version: "0.2.0"
name: resolve
specle_group: Quality
requires:
  - triage
  - revise
  - bugfix
  - refactor
  - define
description: >-
  Dispatch accepted review decisions to follow-up workflows.
usage: >-
  Use only after triage has recorded decisions for all current findings; route accepted work without implementing it directly.
lifecycle:
  accepts:
    - triaged
  transitions:
    - from: triaged
      to: planned
      next: distil
    - from: triaged
      to: approved
      next: commit
    - from: triaged
      to: committed
      next: complete
---

# Resolve triaged review findings

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

Dispatch recorded review decisions without revisiting the triage or silently implementing work outside the selected workflows.

## Workflow

1. Read `.specle/current-change` when present, the target `status.json`, `.agents/policies/{lifecycle,review}.md`, applicable `.agents/steering/` overrides, `.agents/project/review.md`, and the target's `review-findings.json`.
2. Select the target. Default to the locally selected normal change. A non-selected target must be explicitly named. A committed normal change, bugfix, or refactor never replaces `.specle/current-change`. Require an active target with `status: "triaged"` and a decision for every current finding; otherwise, stop and direct the user to `triage`.
3. When the triage target is a pull request, use the final recorded decisions to handle review threads before dispatching follow-up work. For each unresolved thread with a recorded accept, vary, decline, defer, or duplicate decision, reply with that decision and a concise rationale or planned route, then resolve the thread. For deferred work, say it will be addressed in a future change. Distinguish planned work from changes already implemented. Apply recorded decisions to previously triaged threads as well without asking for the same decision again. Leave skipped or undecided threads open. Avoid duplicate replies on retry, and report any reply or resolution that fails so it can be retried.
4. Reconcile existing accepted or varied-action dispatches before dispatching new work. For each recorded resulting work item, determine whether it is complete, incomplete, or failed. Record completed outcomes and do not dispatch them again. Incomplete or failed follow-up work keeps the target `triaged`; report that work item's next step and `resolve <target>` as the reconciliation step after it completes.
5. Identify accepted or varied findings without a completed dispatch. Group ordinary follow-up routes by their recorded route and process groups in P1–P6 order. Keep an independent `define` route pending until every other current finding is terminally no-action or has a completed follow-up. Do not reopen declined, skipped, deferred, duplicate, or completed-dispatch findings.
6. Dispatch each pending accepted or varied group according to its recorded route. Preserve whether its decision was `accept` or `vary`:
   - `revise` — revise the target normal change or explicitly named abbreviated target in place.
   - `prepare-bugfix` or `prepare-refactor` — invoke `define` with the matching `bugfix` or `refactor` kind to create an unselected sidecar at `defined`; this is the default for new bounded follow-up work. Do not activate or plan it unless explicitly requested.
   - `bugfix` or `refactor` with `execution: "execute"` — execute the selected abbreviated workflow only when the user decision or automatic policy explicitly authorises it.
   - `define` — only after every other current finding is settled, create the independent normal change as unselected `defined` work. Do not complete the origin: restore it to `approved` when it has only local review history or `committed` when it has a submitted delivery, then direct it to its own delivery step. Until then, leave the route pending and report the remaining work. A named non-selected target must preserve the unrelated local selection.
7. Update each dispatched finding in `review-findings.json` with its dispatch state, selected workflow, execution mode, resulting spec name when applicable, and any failure or deferred reason. Preserve all source history and decisions.
8. Let each downstream workflow own its lifecycle transition. Do not mark the originating review target complete merely because accepted or varied decisions were dispatched. A committed normal change with accepted or varied implementation work returns through build, verification, review, approval, and commit. For active targets, when every current finding is terminally no-action (`decline`, `skip`, `defer`, or `duplicate`) or has a completed dispatched follow-up, record `review.status: "resolved"` with `findings: 0` and current Unix-second `updated_at`. Restore a previously committed target to `committed` and direct the user to `complete`; restore a locally reviewed target to `approved` and direct the user to `commit`. Only a target whose configured delivery outcome is already evidenced may become `complete`. Never change `.specle/current-change` for a named non-selected target. Report the terminal dispositions and every resulting work item.

## Resolution history

After reconciling every item in a review scope, and before the final lifecycle transition in step 8, append a compact entry to `resolutions` in `review-findings.json`. If a retry finds the same reconciled entry already present, do not append it again; proceed to the missing lifecycle transition. Use the recorded item decisions and dispatch states, not claims from external reviews. Record `outcome`, Unix-second `resolved_at`, contributing `source_ids`, scoped `item_ids`, and a `counts` object with `total`, `accepted`, `varied`, `no_action`, `dispatched`, `completed`, `pending`, and `failed`. Count declined, skipped, deferred, and duplicate decisions as `no_action`; count dispatches by their actual recorded state. Include pending or failed counts when reconciliation has established those states, without representing the follow-up as completed.

When an item outcome is known, record its concise agent-authored `outcome` from the reconciled decision and dispatch evidence. Preserve existing entries and all source, item, decision, dispatch, and unknown fields. An entry summarises its scope rather than replacing items. On retry, do not append a duplicate for the same scoped outcome and dispatch states; append a new entry when a later reconciliation produces a distinct final outcome.

## Boundaries

- Do not re-triage, alter decisions, or downgrade severity.
- Do not implement code, tests, or task steps directly; only the selected downstream workflow may do so.
- For a pull-request triage target, reply to and resolve review threads only as described above. Do not make other external review or tracker writes.
- Do not dispatch a direct execution route without explicit recorded authorisation.

## Next

After explicit invocation and successful dispatch, read `.agents/project/automation.md`. In `decision-gated` mode, continue through the selected downstream local workflow with its explicit target name; never bypass a downstream preflight or delivery boundary.

- If a dispatched accepted or varied follow-up remains incomplete, follow its reported next step, then invoke `resolve <target>` to reconcile it.
- When Resolve completes the selected target, no lifecycle step remains.
