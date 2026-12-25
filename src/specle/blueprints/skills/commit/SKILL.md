---
specle_managed: true
specle_version: "1.1.0"
name: commit
specle_group: Integration
requires:
  - review
description: >-
  Deliver approved Specle work according to project policy.
usage: >-
  Use after local review approves a change, release, bugfix, refactor, or docs change to perform its configured commit, push, and pull-request delivery actions.
lifecycle:
  accepts:
    - approved
  transitions:
    - from: approved
      to: committed
      next: complete
---

# Commit approved work

Use the `control-directory` workflow before accessing Specle records.

Prepare or perform delivery for an approved target. This skill distinguishes local approval from final external delivery.

## Short operation locks

Lock the target and all delivered related changes for bounded delivery-evidence and lifecycle updates. Release locks before confirmation, Git delivery, external calls or waiting. Use the `operation-locks` workflow.

## Workflow

Treat `release` as selected change-like work and `docs` as a named sidecar, preserving their applicable lifecycle, reservation and delivery safeguards. A docs sidecar does not require a detailed task plan; a release does not require a capability proposal or release-specific distillation. Preserve kind-specific requirements when reconciling findings and applying the workflow below.

Use the `milestones` workflow for any lifecycle milestone recorded by this skill.

Apply the lifecycle policy when recording a transition.

1. Read `.specle/current-change` when present, the selected target's `status.json`, `.agents/policies/{lifecycle,delivery,testing,context}.md`, applicable `.agents/steering/` overrides, and `.agents/project/{delivery,security,testing,context,automation}.md` together with `.agents/policies/automation.md`. Context remains optional and never blocks delivery.
2. Select the locally selected approved target by default. A non-selected target must be explicitly named, have `status: "approved"`, and must not replace `.specle/current-change`. Stop if delivery policy is missing or incomplete; direct the user to `onboard`.
3. Read the target’s tasks, review evidence and its `delivery` field in `status.json` when present. Do not infer a delivery reference from a branch or pull request.
4. For a selected primary parent, derive candidate sidecars only from its own `relationships` entries with `delivery: "with-related-change"`. A declaration naming an archived cancelled sidecar is historical, not an active candidate; preserve it and continue without requiring reciprocal validation. Validate each remaining candidate as an active bugfix, refactor, or docs sidecar with matching kind and exactly one reciprocal declaration. Include ready linked sidecars by default unless the user chooses separate delivery; leave unready or separately delivered linked work in place for completion to unlink if necessary. A committed sidecar included in this delivery must have matching delivery evidence. Do not audit which code the user chose to include or infer additional work. Run applicable project-required pre-delivery checks, including any configured secret check.
Before delivery, use the `capability-merge` workflow in stage mode for the target and each included sidecar whose implemented work affects capabilities. Refresh only their pending sections; a planning proposal alone is not implementation evidence. Release its locks before delivery or user interaction.
5. Apply the pre-commit confirmation choice from the portable and project automation policies. A complete decision-gated policy may waive the separate local commit confirmation, but never authorises external delivery. Explain the exact planned external action and obtain explicit user authorisation before any external write. If required authority or policy is absent, provide exact instructions and leave the target approved.
6. Immediately before recording each delivered member as `committed`, check `.agents/policies/context.md` for the new-delivery milestone. After recording the durable delivery evidence and transition, reconcile the milestone per member. A retry or update of the same delivery is not a new delivery. Apply the selected model:
   - **Local-only Git:** create the authorised local implementation commit, record its commit and applicable branch evidence with current Unix-second `updated_at` on the parent and each validated sidecar, and move every delivered member to `committed` for joint archive finalisation. If the work has reached the configured default branch, use the `capability-merge` workflow in reconcile mode after that delivery succeeds.
   - **Local branch / local branch with upstream:** require the configured delivery branch and verify the checkout matches it. Create the authorised implementation commit on that branch and record its branch and commit in each delivered record with current Unix-second `updated_at`, moving them to `committed`. Preserve existing correction loops on the same branch. Do not create, query or require a PR or push as part of this commit.
   - **Direct shared upstream:** create the authorised delivery-branch implementation commit and push it. Record its commit and applicable branch evidence with current Unix-second `updated_at` on every delivered member, then move them to `committed` for joint archive finalisation. If the delivery reached the configured default branch, use the `capability-merge` workflow in reconcile mode after the push succeeds. Do not create `delivery.completion`; that object is branch-PR identity only.
   - **Branch and pull request:** normally create or update the approved branch delivery, push it, and create or update the reviewable change request. When `delivery.follow_up.state` is `pending`, this is follow-up to an already completed delivery: use the fresh branch prepared for this follow-up, or create it if preparation has not already done so, and create a separate PR; never update the original PR. Choose its base and target case by case from the actual dependency and project policy; when the original PR is open, either its branch or the configured final target may be appropriate. Ask the user if the intended target is unclear. Inspect existing evidence on retry to avoid creating a duplicate PR. After the new delivery succeeds, under the change lock append the prior delivery identity and its evidence to `delivery.previous`, retaining earlier entries without nesting `previous` or copying the pending `follow_up` intent, record the new reference, head and target in `delivery`, and remove the pending follow-up intent in the same durable update. Preserve the intent and existing delivery if creation or recording fails. Record the delivery reference, head branch, target branch, current delivery event, and Unix-second `updated_at` in each delivered member's `status.json`, then move every delivered member to `committed`.
7. Preserve `.specle/current-change` whenever the selected target is non-selected. Report the delivery members, evidence recorded, and next delivery action. For branch-and-pull-request delivery, state: `Next: complete` to finalise on the existing PR, or `triage <change-name>` to address external reviews.

When a local-only, local-branch or direct-delivery operation completes an included abbreviated sidecar, retain its relationship and delivery evidence in its own status before completion finalisation archives it.

## Spike records

A spike does not create a project commit. Record its findings and outcome; use `complete` to finalise the spike and `sync` for change record delivery. Preserve experimental work according to the user’s direction.

## Boundaries

- Never make an external write without explicit user authorisation and applicable project policy.
- Never stage unrelated files or infer a branch, destination, pull-request format, or secret-scanning policy.
- Do not merge a pull request; `complete` owns final branch-and-pull-request delivery.
- Do not create a separate delivery record or depend on queued future schema work.

## Next

- `complete` — to finalise the current branch-and-pull-request delivery and request auto-merge.
- `complete` — archive and finalise local-only, local-branch or direct-delivery work according to the configured model.
- `triage <change-name>` — when external review feedback arrives for a committed target.
