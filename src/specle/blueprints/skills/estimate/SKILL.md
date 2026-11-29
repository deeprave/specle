---
name: estimate
specle_group: Planning
description: >-
  Estimate Specle work complexity and planning depth.
usage: >-
  Use before implementation to size an active change and decide whether design is warranted; it is advisory and performs no implementation.
lifecycle:
  accepts:
    - defined
    - spiking
  transitions:
    - from:
        status: defined
        kind: change
      to:
        status: estimated
        kind: change
      next: design
---

# Estimate complexity

Provide an advisory complexity assessment for the current (or described) work. This does not block
anything.

## Change independence

Specs are independent by default. A queued or future spec must not create a dependency through ordering, conceptual overlap, or anticipated functionality. Record a dependency only for an obvious, already-implemented technical prerequisite or an explicit user decision, and make it visible in the estimate and affected change artifacts. Constraints, features, expectations, and functionality from a future change must not constrain this change until that future change is implemented.

## Workflow

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

1. Read `.specle/current-change` when present and the target's `status.json`. Default to the selected normal change. A named unselected normal change or spike is valid for advisory estimation only; it must remain unselected. A spike may be estimated at `defined` or `spiking`.
2. Read `requirements.md` (or `spec.md`) thoroughly.
3. Read the relevant authoritative `.agents/project/` documents and the codebase to understand the
   current state, project constraints, and blast radius.
4. Skim relevant archived specs under `.specle/archive/` for similar efforts.
5. Read `.agents/policies/lifecycle.md` and any applicable `.agents/steering/` override before recording state.

## Output

Write `estimate.md` in the spec folder with the following. For a spike, size the bounded investigation effort, not a delivery estimate or deadline; describe the research scope and risks rather than implementation file and task counts:

- **T-shirt size**: S / M / L / XL
- **Breakdown**: for a normal change, new files (~N), modified files (~N), estimated tasks (~N), and key risks; for a spike, research scope, effort and risks.
- **Confidence**: High / Medium / Low
- **Recommendation**: for a normal change, describe planning risks and any reason to split the work; S-sized work proceeds to tasks and M/L/XL to design. For a spike, describe the bounded investigation and research risks.
- **Similar past work**: reference relevant memory/changes.

If estimating the selected normal change, update its lifecycle status to `estimated` and write `updated_at` as current Unix seconds. For a spike, retain its existing `defined` or `spiking` status and update `updated_at`; never advance it through normal planning states. A named unselected
estimate records only that change's artifact; it does not change `.specle/current-change`.

## Next

After estimating a spike, return to the invoking `activate` workflow if activation requested the estimate; otherwise report `activate <spec-name>` as its next action. After recording a successful estimate for the selected normal change, read `.agents/project/automation.md`. In `decision-gated` mode, invoke `tasks <spec-name>` for S-sized work or `design <spec-name>` for M/L/XL work; otherwise report it and wait. For a named unselected change, stop and report `activate <spec-name>` regardless of progression policy.

- `tasks` for S-sized work, or `design` for M/L/XL work.
