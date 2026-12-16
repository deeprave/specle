# Examine session registry contention

## Problem

Specle's session registry currently stores session associations together in `.specle/sessions.json` and serialises mutations through `.specle/sessions.lock` in the main worktree. Independent session operations therefore share a coordination point even when they concern separate resources.

## Intended outcome

Examine whether a refactor can avoid unnecessary contention between operations on separate session resources while preserving correct coordination for operations that actually share state. Consider a `.specle/sessions/` directory with per-resource records and appropriately scoped locks, alongside other approaches. Choose an approach based on the existing session workflows and observable concurrency needs rather than assuming the directory layout is the answer.

## Scope and boundaries

- Inspect session creation, registration, listing, update and cleanup, including how records are located across worktrees and what operations must remain atomic.
- Identify independent session resources and any genuinely shared invariants; consider whether separate records and locks avoid unrelated contention without losing consistency.
- Assess portable filesystem behavior, record identity, concurrent updates, stale associations, recovery and any changes to existing session data or user-facing commands.
- Preserve session behavior and user work. Do not silently discard associations or worktrees.
- `support-control-plane` separately proposes shared project registration and reuse of session-registry implementation. Consider the overlap without assuming either change is implemented first or establishing a dependency.

## Open questions

Whether a directory-per-session, per-resource files, or another representation is appropriate; how operations that span multiple sessions are coordinated; and whether existing registry data needs a compatibility or transition path. Resolve these during activation and design, using observed needs.

## Verification direction

Establish existing behavior, then verify that independent session operations can proceed without unnecessary shared contention, while same-resource and multi-resource updates remain consistent and current session commands preserve their intended behavior.
