---
specle_managed: true
specle_version: "1.1.0"
name: bugfix
specle_group: Alternatives
description: >-
  Fix bounded defects with abbreviated test-first work.
usage: >-
  Use for a clear, bounded defect that needs a reproduction and regression test; use change when the work introduces new behaviour or broader scope.
lifecycle:
  accepts:
    - defined
    - planned
    - building
  creates:
    - defined
    - planned
---

# Bugfix (abbreviated TDD)

Resolve shared record paths through `.agents/policies/control-paths.md` before using the paths in this skill.

Resolve a defect with a lightweight, reproduce-first flow without displacing unrelated active work.

A spec name MUST begin and end with a letter or digit, be lowercase, and be Unicode NFC-normalised and consist of non-empty components of Unicode alphanumeric characters or Unicode combining marks, separated by single ASCII hyphens (`-`); leading, trailing, and repeated hyphens are invalid. The entire name MUST NOT be `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, or `LPT1`–`LPT9`, case-insensitively. A new slug SHOULD be verb-led, for example `fix-`, `add-`, or `create-`, but this is a recommendation rather than a validity requirement.

## Short operation locks

Lock a new or existing named spec for its creation or updates; lock all related named specs for relationship updates and use `--archive` for archived-name checks. Follow `.agents/policies/locking.md` for acquisition, revalidation and release.

## Preparation-only hand-off

When `activate` or `distil` invokes this skill for an existing named item in preparation-only mode, read its status and existing artifacts, fill only missing or incomplete kind-specific specification and task prerequisites, and return the result to the calling skill. Revisit completed preparation when the spec or design has changed. Do not create another record, select a change, alter delivery relationships, invoke `build`, or execute tasks in this mode. Report an actionable failure if the prerequisites cannot be established. The caller resumes its own workflow on success.

When the user explicitly requests joint delivery of an existing named item with the selected normal change, re-read both records and establish the reciprocal relationship as one recoverable update under lifecycle policy. Do not infer this request from activation or overwrite a conflicting relationship.

## Workflow

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

1. Read `.specle/current-change` when present and preserve its selected change; this workflow must not replace it.
2. Read the relevant authoritative `.agents/project/` documents, then understand the bug from the description and inspect the codebase to find the relevant area.
   If the user names an existing active bugfix, locate its matching `status.json` and read its `spec.md` and `tasks.md` when present, complete missing preparation from steps 3 and 5 without replacing existing artifacts or creating a new status record, and continue at step 6. Do not create another directory or status record.
3. Create a spec folder `.specle/specs/<slug>/` with a short `spec.md`, using a slug unique across active and archived specs, containing:
   - Bug description.
   - Expected behaviour and actual behaviour.
   - Steps to reproduce, if inferable.
   - Root-cause analysis and fix approach.
   - Regression-test evidence to establish during the work.
4. Add a matching versioned `status.json` with `"$schema": "specle://schemas/change-status/1.0"`, `kind: "bugfix"`, `status: "defined"`, `created_at` set to current Unix seconds as a JSON number, `activated_at: null`, empty progress, `not-run` verification/review, `delivery: null`, and empty relationships/dependencies. Do not change `.specle/current-change`.
   When selected parent work exists, preserve its selection and prepare this sidecar independently. Do not create a relationship during definition or activation; Build creates any applicable historical delivery link only on this sidecar's first transition to `building`.
5. Create `tasks.md` (test-first):
   - Write a failing test that reproduces the bug.
   - Implement the fix.
   - Confirm existing tests still pass.
6. An active normal change does not block named sidecar implementation. Register and build the sidecar under lifecycle policy; Build alone creates any applicable historical delivery link on its first transition.
7. If the user asks to prepare the bugfix without implementation, update only the matching status to `planned` with current Unix-second `updated_at`, then report its generated spec name and stop. Later `activate`, `build`, and `verify` requests must name that bugfix explicitly.
8. Otherwise, once preparation is complete and before changing activation status or the sidecar registry, enforce the lifecycle policy limit: when no normal change is selected and a different sidecar is registered, stop without activating this one. Then check the first-activation guidance in `.agents/policies/context.md`. Set `activated_at` to current Unix seconds only if null, preserve it on resume, and set a `defined` record to `planned` with current Unix-second `updated_at`. After the durable update, reconcile its activation milestone. Invoke `distil <spec-name>` when planned, then `build <spec-name>`; preserve an already `building` record and continue its build without repeating distillation. Build owns task completion, progress, and the `building` transition.

## Critical

- Write the failing test **first**, then fix. A bug fix without a regression test is incomplete.
- Run the regression test and the project's documented quality gates.
- A bugfix is non-selected work. Never replace `.specle/current-change`.

## Next

- `activate <spec-name>` — commence a prepared named bugfix.
- `build <spec-name>` — resume implementation.
- `verify` — verify the named bugfix against this abbreviated contract and update its status without selecting it.

`build` owns progression to verification after implementation.
