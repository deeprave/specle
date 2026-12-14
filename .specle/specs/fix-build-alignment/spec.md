# Align Build confirmation with first entry

Build currently requires a pre-build alignment summary and explicit confirmation whenever a normal specification is `distilled`, including after a review finding has been triaged, resolved, and revised. That repeats a decision which is already addressed by the review-fix summary and subsequent revision, despite the record retaining `first_build_at` as durable evidence that the specification has previously entered Build.

Require the ordinary Build alignment confirmation only when a normal specification first enters Build: `first_build_at` is unset. Once a valid first-build timestamp exists, later Build entries proceed under the revised task plan without a second routine confirmation. This preserves first-entry alignment while removing unnecessary friction from the review-correction loop.

## Scope

- Make the Build alignment gate conditional on the target record lacking `first_build_at`.
- Preserve the full summary and explicit confirmation for a first entry to Build.
- Permit a previously built specification to resume Build after triage, resolve, and revise without another routine alignment confirmation.
- Keep `first_build_at` write-once and use it as the sole evidence for this gate.
- Update lifecycle and automation guidance, together with focused behavioural coverage.

## Boundaries

- This does not change the decision-gated policy choices introduced by `add-alignment-policy`; an enabled first-build confirmation remains mandatory.
- This does not bypass material decisions, verification failures, triage completion, review, delivery authority, or ordinary task execution.
- This does not infer prior Build entry from lifecycle status, task checkboxes, or review history when `first_build_at` is absent or invalid.

## Verification direction

Exercise a first Build entry, a later Build entry after the review triage/resolve/revise cycle, and records with absent or malformed first-build evidence. Prove that only the first path requests ordinary alignment confirmation while all lifecycle safeguards and task progress remain intact.
