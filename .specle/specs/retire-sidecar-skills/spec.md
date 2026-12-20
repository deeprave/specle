# Retire sidecar skills

`define` already creates unselected `bugfix` and `refactor` records, but the separate `bugfix` and `refactor` skills still duplicate record creation and retain their own preparation paths. This splits one lifecycle across competing entry points and leaves obsolete skill names throughout managed guidance.

Use `define [<type>] <slug>` as the general invocation, with `change`, `bugfix`, `refactor`, and `spike` supported and `change` the default when type is omitted. Make `define` the sole creator of every supported spec kind. It must absorb the complete abbreviated contracts and safeguards for bugfix and refactor records: defect reproduction and regression direction for bugfixes; current/target state, behavioural invariants, and baseline direction for refactors; and their initial task-plan requirements. Retire the managed `bugfix` and `refactor` skills entirely.

`activate`, `build`, `verify`, review, delivery, completion and reporting continue to distinguish the durable `bugfix` and `refactor` kinds where their behavioural contracts differ, but no workflow may invoke, require, document, index, or route through the retired skills.

The next release retains both retired skills in the skills changelog with *retired* in their version cells. Update release guidance now; apply the changelog changes during the release workflow.

## Boundaries

- This preserves `bugfix` and `refactor` as durable kinds and preserves their non-selected sidecar lifecycle.
- It does not convert sidecars into normal changes or weaken reproduction, regression, invariant, baseline, verification, review, or delivery safeguards.
- Existing active and archived records remain readable; migration must not require rewriting archives.
- The change does not alter unrelated normal-change or spike workflows.

## Verification direction

Exercise direct definition and activation of both sidecar kinds, their required contract/task artifacts, named build and verification, sidecar registry/relationship behaviour, installed/blueprint inventory retirement, next-action reporting, and existing-record compatibility. Verify that no supported workflow references the retired skills.

New definitions are published only after their required artifacts and initial status have been prepared together in a temporary sibling directory, so an interrupted preparation does not block the final slug.

Spec discovery skips period-prefixed collection entries; shared guidance retains existing name validity rules. Publish a spike before estimating it.
