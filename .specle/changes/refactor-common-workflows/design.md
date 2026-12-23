# Design: Common managed workflows

## Overview

Introduce managed workflow documents alongside skills and policies. A skill remains the user-facing entry point: it names a workflow for reusable procedural steps and retains its own task-specific decisions and boundaries. Distil repeated rules and invariants into managed policies instead of duplicating them or disguising them as procedures.

The audit in `workflow-audit.md` covers all 29 distributed skills and the two project-only skills. Use it to identify applicable refactors, including skills that currently reference shared records without resolving paths. Do not put project-specific behavior or named project specs into distributed guidance.

## Architecture and resolution

```text
skill → logical workflow name → policies/workflows.md
                                  └─ ../workflows/<name>.md
workflow → caller-supplied context + applicable policies → procedure
```

A skill refers to a concise logical name, for example “the `control-directory` workflow”. `workflows.md` tells the agent to resolve the name from the directory containing that policy using `../workflows/<name>.md`, and to read the resolved document before carrying out the procedure. Resolution is relative to the actual policy document, not the current project or a hard-coded `.agents` path; the same guidance therefore works from a global installation. This is an agent-interpreted Specle convention, not a Codex resource resolver or new public CLI command.

The installed managed layout is `policies/workflows.md` and `workflows/<name>.md` under the selected guidance root; packaged counterparts live under `src/specle/blueprints/`. Use short descriptive names such as `control-directory`, not long verb-led phrases. Each workflow has YAML front matter with `name` matching the file stem, `description` describing its purpose, `usage` stating when it applies, and existing `specle_managed` and `specle_version` fields. It is a managed document, not a discoverable user-facing skill and not an entry in the skill index.

Use an explicit, consistently written logical-reference form in managed skills and managed workflows so validation can identify references without guessing from arbitrary prose. The readable form names the workflow, for example `Use the control-directory workflow`; document the convention in `workflows.md`. The validator checks declared references in both managed skills and managed workflows against the corresponding managed workflow names. Apply the same policy-relative resolution and diagnostics to either caller. Preserve ordinary prose and project-owned documents; do not scan unrelated prose as if every mention were a managed reference.

## Procedure and policy boundaries

Use the audit to extract cohesive common procedures for control-directory resolution, bounded operation locking, reservation checks, target and selection resolution, lifecycle milestones, sidecar preparation, progression and confirmation, capability snapshots and review follow-up where the common steps are genuinely shared. Names and exact boundaries may be refined to avoid one-line or redundant documents. Each workflow identifies required caller inputs, outputs, relevant failures and stop conditions.

Lock sets, timeout, ownership, target eligibility, decision gates, project-specific authority, pause and recovery phases, and skill-specific lifecycle transitions remain explicit at their call sites. Repeated name and independence rules belong in a policy or existing authoritative contract rather than a second validation implementation. Do not collapse bugfix regression work into refactor invariants or conflate planning capability snapshots with completion-time application.

Audit and refactor all affected managed skills and update corresponding installed copies. The two project-only skills may reference managed workflows when appropriate but remain project-owned and are not added to the packaged inventory. Follow release-time managed document versioning.

## Distribution and validation

Extend the existing managed inventory so packaged and installed workflows are discovered as versioned resources with metadata validation. Reuse the existing resource comparison and update planning where appropriate, without assuming that the current policy-only scanner or obsolete-policy cleanup already supports workflows. Package blueprints, install them through `init`, and apply the same update planning, dry-run, conflict, confirmation, force and recovery principles as the existing managed resources.

Validate workflow filename/name agreement, required front matter and declared managed references, and provide actionable diagnostics for missing, malformed or unresolved managed workflows. Resolve relative to the relevant guidance root. Do not replace, delete or treat user-owned workflow documents as managed merely because they are in the workflow directory; preserve existing project-owned content and explicit update safeguards. Keep skill discovery and the generated skill index focused on skills.

### Recovery and ownership boundaries

The operation-lock workflow stops on an archived record only when its caller requires an active spec; callers that explicitly allow archived targets retain their own collection locks and eligibility rules.

Keep packaged workflow validation strict. For an explicit `update --force`, allow a malformed installed workflow that is demonstrably Specle-managed to be included for replacement without treating arbitrary project-owned files as managed. Keep ordinary validation and non-force updates strict. A non-UTF-8 file whose ownership cannot be established remains untouched; a workflow identifiable as managed but undecodable produces a clear metadata diagnostic. Do not silently overwrite an undecodable file of unknown ownership, including at a managed destination.

## Errors and output

Report the affected skill or workflow, logical workflow name and expected resolved location when a managed reference cannot be satisfied. Invalid managed metadata and installation conflicts use the existing inventory/update diagnostic and confirmation patterns. A failed preflight or unresolved conflict must not partially apply a managed update. Keep the exact interface and rendering consistent with existing CLI conventions; do not expose workflow internals as a new user-facing command without a separate decision.

## Capability impact

- **Modified — Managed skill distribution:** discover, validate, install and update managed workflow documents and policy while preserving user-owned content.
- **Modified — Spec lifecycle and planning:** skills use shared procedures and policies while retaining their existing behavior, locks, reservations and decisions.
- **Modified — Workflow help:** document how agents resolve workflow references and preserve the existing skill entry points.

## Test strategy

Use meaningful positive contract checks for logical name resolution relative to the policy location, including a global-style guidance root; metadata name, description and usage; inventory, initialization, update, dry-run and project-owned content preservation; and representative refactored skill behavior. Exercise the specified missing-reference and conflict diagnostics as supported error contracts. Run project pytest, ruff, formatting, ty and Specle validation gates. Do not add tests whose purpose is to assert that a removed or renamed interface no longer exists.
