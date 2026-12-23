# Fix early revision

## Defect

Activating a normal change automatically runs estimate, design, task planning and capability distillation before it gives the user a chance to review and discuss the work. The first mandatory confirmation occurs only at Build, after all pre-build artifacts have been generated.

When that Build alignment summary exposes a correction, Build directs the workflow to `revise`, but the `revise` skill accepts only `triaged` and `committed` records. A `distilled` pre-build change cannot follow that route, leaving no valid lifecycle path for the correction.

## Expected behaviour

After activation selects a normal change, the workflow uses `explain` to present the current change and requests confirmation before automatic pre-build planning starts. This early discussion complements, rather than replaces, Build’s later implementation-alignment confirmation.

Every pre-build normal-change stage can be revised before implementation: definition and requirements, estimate, design, task plan and distilled capability proposal. A revision resets the active change to `defined`, preserves planning artifacts for reconciliation, and continues through estimate, design, tasks and distillation before Build presents a fresh alignment summary. It does not re-run activation or explanation because the normal change remains selected. A revised sidecar resumes at `planned` and continues at distillation.

## Reproduction

1. Activate a defined normal change.
2. Observe that activation immediately creates planning artifacts through distillation without an early discussion boundary.
3. Correct the Build alignment summary.
4. Observe that Build advises `revise`, but `revise` rejects the distilled record.

## Likely cause and fix approach

Activation treats Build as the only confirmation boundary. Lifecycle declarations and guidance for `revise` do not include pre-build statuses or define how to reset definition/requirements, estimate, design, task or capability artifacts. Update the affected skills and lifecycle contract so activation invokes an explicit explanation/confirmation step and revision has a valid, narrowly defined return path for every pre-build stage.

## Regression evidence

Add behavioural coverage that verifies activation stops for explanation confirmation before planning, and that accepted pre-build corrections can re-enter planning from each applicable stage without bypassing or corrupting lifecycle records.

## Boundary

This bugfix may be activated as a concurrent sidecar with `add-online-install`, but definition alone creates no sidecar registration, lifecycle selection or reciprocal delivery link.
