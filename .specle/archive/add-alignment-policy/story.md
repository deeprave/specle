# Add configurable alignment policy

Decision-gated progression currently mandates stops for post-activation explanation, pre-build alignment, and commit authority. That is safe by default, but it prevents a project from choosing an expedited, uninterrupted local path through its intended lifecycle gates.

Extend onboarding and project automation guidance so a project using decision-gated mode can explicitly choose which of those alignment stops still require confirmation. The default remains the existing cautious behaviour. When a project opts out of all three stops, normal lifecycle skills continue through their existing gates through commit; delivery actions such as push or pull-request creation remain governed by delivery policy and their own authority rules.

## Scope

- Add an onboarding choice for post-activation alignment, pre-build alignment, and pre-commit confirmation when decision-gated mode is selected.
- Record the choice in project `automation.md` as portable, explicit policy.
- Make `activate`, `build`, and review/commit hand-off honour those choices without skipping lifecycle work, quality gates, review, or delivery authority.
- Preserve current mandatory-stop behaviour when guidance is absent, manual mode is selected, or a project keeps a specific stop enabled.

## Boundaries

- This does not authorise external writes, push, pull-request creation, or merge.
- This does not remove material-decision, verification-failure, or triage-summary stops.
- It does not change normal lifecycle statuses or delivery policy.

## Verification direction

Check the managed guidance for default compatibility, onboarding collection and output, every individual alignment choice, all-stops expedited progression through approval and commit hand-off, and preserved delivery-authority boundaries.
