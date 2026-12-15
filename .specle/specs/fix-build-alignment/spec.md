# Align Build confirmation with first entry

Build currently requires a pre-build alignment summary and explicit confirmation whenever a normal specification is `distilled`, including after a review finding has been triaged, resolved, and revised. That repeats a decision which is already addressed by the review-fix summary and subsequent revision, despite the record retaining `first_build_at` as durable evidence that the specification has previously entered Build.

Require the ordinary Build alignment confirmation only when a normal specification first enters Build: `first_build_at` is unset. Once a valid first-build timestamp exists, later Build entries proceed under the revised task plan without a second routine confirmation. This preserves first-entry alignment while removing unnecessary friction from the review-correction loop.

## Scope

- Make the Build alignment gate conditional on the target record lacking `first_build_at`.
- Preserve the full summary for a first entry to Build and require explicit confirmation unless the configured decision-gated policy disables it.
- Permit a previously built specification to resume Build after triage, resolve, and revise without another routine alignment confirmation.
- Keep `first_build_at` write-once and use it as the sole evidence for this gate.
- Update lifecycle and automation guidance, together with focused behavioural coverage.

## Boundaries

- This does not change the decision-gated policy choices introduced by `add-alignment-policy`; an enabled first-build confirmation remains mandatory.
- This does not bypass material decisions, verification failures, triage completion, review, delivery authority, or ordinary task execution.
- This does not infer prior Build entry from lifecycle status, task checkboxes, or review history when `first_build_at` is absent or invalid.

## Verification direction

Exercise supported first Build and corrective re-entry behavior, and inspect guidance for absent or malformed first-build evidence. Check that only first entry requests the configured ordinary alignment confirmation while lifecycle safeguards and task progress remain intact.

## Diagnosis and approach

The Build skill currently applies its `distilled` alignment preflight without considering whether `first_build_at` already records a prior Build. A correction that returns to `distilled` therefore repeats the routine stop. Update the Build and lifecycle guidance to distinguish first entry from corrective re-entry using valid numeric `first_build_at`, preserve the configured first-entry alignment choice, and report malformed evidence as a status-record defect.

Regression evidence will cover the supported first-entry and corrective-re-entry routes and preservation of the original first-Build timestamp. The existing policy against negative regression tests applies.

## All-declined triage

When every finding in the current triage scope is declined and there are no follow-up or review-response actions to perform, record the decisions and proceed directly to verification without requiring `resolve`. Preserve the decision summary and review history. Other dispositions and outstanding actions retain their existing resolution workflow.

The all-declined verification hand-off honours an explicitly named, previously delivered normal change with retained delivery evidence, without replacing the local selection.
