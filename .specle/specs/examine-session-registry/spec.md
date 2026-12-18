# Examine session registry contention

## Problem

The shared session registry stores one record per spec in `.specle/sessions/`, while registration and removal use a common `.specle/sessions/.lock`. Independent session operations therefore share a coordination point even when they concern separate resources.

## Intended outcome

Examine whether a refactor can avoid unnecessary contention between operations on separate session resources while preserving correct coordination for operations that actually share state. Consider per-resource records and appropriately scoped locks, alongside other approaches. Choose an approach based on the existing session workflows and observable concurrency needs rather than assuming the directory layout is the answer.

## Scope and boundaries

- Inspect session creation, registration, listing, update and cleanup, including how records are located across worktrees and what operations must remain atomic.
- Identify independent session resources and any genuinely shared invariants; consider whether separate records and locks avoid unrelated contention without losing consistency.
- Assess portable filesystem behavior, record identity, concurrent updates, stale associations, recovery and any changes to existing session data or user-facing commands.
- Preserve session behavior and user work. Do not silently discard associations or worktrees.
- `support-control-plane` moves the existing shared session registry into the Git-ignored control-directory `sessions/` directory with one `<spec>.json` record per registered spec and its worktree session. Consider the overlap without assuming either change is implemented first or establishing a dependency.

## Possible multi-project context

If Specle later supports multiple projects sharing a control directory, examine the wider consequences for registry identity, scoping, coordination and layout. The following is a possible layout for discussion, not an established requirement; `.specle/` represents the control directory, which may have another name:

- Cross-project specs: `.specle/specs/`; project-specific specs: `.specle/specs/{project}/`.
- Cross-project archives: `.specle/archive/`; project-specific archives: `.specle/archive/{project}/`.
- Project-specific capabilities: `.specle/capability/{project}/`.
- Project-specific session registry: `.specle/sessions/{project}/`.

Consider the per-spec session records established by `support-control-plane`, and assess how they interact with project scoping and independent session resources alongside other approaches. Multi-project support and these paths are not assumed to be implemented by this investigation.

## Open questions

Whether the per-spec session records or another representation are appropriate; how operations that span multiple sessions are coordinated; and how session records should evolve. Resolve these during activation and design, using observed needs.

## Verification direction

Establish existing behavior, then verify that independent session operations can proceed without unnecessary shared contention, while same-resource and multi-resource updates remain consistent and current session commands preserve their intended behavior.
