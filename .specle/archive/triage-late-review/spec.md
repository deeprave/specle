# Triage late review of milestone hand-off changes

## Context

Sourcery submitted seven review comments on [PR #94](https://github.com/deeprave/specle/pull/94) after the pull request merged and `fix-milestone-updates` was archived. The review arrived after the completion preflight saw no review threads. The original archived change remains immutable.

## Objective

Triage the actual late review comments against the merged guidance and existing decisions, one finding at a time. Establish whether any outstanding issue warrants a small, focused correction; if not, record the decisions without inventing implementation work. Do not treat reviewer claims or suggested fixes as established defects.

## Review scope

The seven comments concern cancellation milestone ordering, whether completed archives have timestamp evidence, identity after non-PR delivery updates, context permissions during cancellation retry, first activation of previously started sidecars, concurrent context writes, and spike activation ordering. Preserve the specific thread sources and distinguish genuinely new findings from matters already considered and declined during `fix-milestone-updates`. Prior decisions are not implicitly reopened.

The review should establish actual behaviour and evidence before recommending a disposition. In particular, `complete` currently records `archived_at`, and the archived status for the original change contains it; the review claim that completion never sets it requires scrutiny. Other comments may reflect wording ambiguity rather than proven behaviour.

## Expected outcome and boundaries

Obtain the user's decision for each distinct finding, record the result, and route only accepted, in-scope corrections through the appropriate workflow. If no actionable fix is accepted, conclude the triage without fabricating a defect or implementation. Any review replies follow project delivery policy and user direction; do not modify the archived original change. Keep unrelated work untouched.

## Verification direction

For any accepted correction, verify the actual documented behaviour and relevant existing quality gates. Do not create workflow tests. Where all findings are declined or already settled, document the evidence and dispositions without claiming a fix.

## Accepted correction

Clarify the spike activation sequence in the bundled and installed activate skill: write the durable status including `activated_at` first, then reconcile its milestone. Preserve all other behaviour and managed document versions.
