# Design: Spec reservations

## Overview

Use a Git-ignored `.reservation.json` inside each spec directory. Skills, rather than the CLI, create and manage reservations and use short operation locks to coordinate bounded reads and updates. Read-only inspection remains available. The record has no expiry and cannot be taken over automatically.

## Architecture

The owning session establishes its identity, checks the target reservation under the spec lock, and creates the record before starting protected work. Delegated agents receive the owner's identity as part of their task and are participants by default. A separately opened session establishes its own identity. Skills check ownership before mutating reserved specs; a conflict is shown to the user and can be overridden only at the user's direction. Release and takeover recheck the record under the spec lock. Never hold a short lock while waiting for the user.

Pausing retains the reservation. The owner can resume; another session must obtain explicit user-directed takeover before resuming. Completion and cancellation release applicable reservations only after the relevant archival succeeds. If archival fails, preserve or restore each active spec’s reservation under the short locks before releasing them; preserve exact owner and participant information and report any failed restoration. This implementation coordinates only actors sharing the same spec directory and short-lock domain; shared worktrees depend on their own future management design and are not an implicit prerequisite.

## Record and identity

Proposed record: `spec`, `owner` (session identifier and optional display information), `participants` (delegated agent identifiers where available), and `created_at`. Record the owning session as the authorisation boundary; participating agents act on its behalf and do not become independent owners. Use the host session identifier when available; otherwise the session generates a unique identifier and retains it for the session. Pass that owner identity to delegated agents in their task context. Record delegated participant identifiers when available; remove a participant when its delegated work ends, while preserving the session reservation. A separate session generates or uses its own identifier. Do not invent host identifiers or infer that a session has ended. A later session without the owner identity requires explicit takeover.

## Conflicts and recovery

Present the reservation holder and target. On explicit user takeover, reacquire the short lock, reread the reservation and take ownership only if it is still the record the user reviewed; otherwise report the changed state. Missing or malformed information requires user-directed handling. Preserve the spec and unrelated work. Do not claim liveness from a timestamp or a worktree.

## Capability impact

- **Added: spec reservations** — session ownership, delegated participation, conflict handling and release.
- **Modified: spec lifecycle and planning** — check reservations at lifecycle mutations, including activation, pause, completion and cancellation.
- **Modified: isolated sessions** — separate sessions retain distinct ownership.
- **Spec operation locking** remains the bounded coordination mechanism; no change to its lock semantics is proposed.

## Verification

Verify supported acquisition and release, delegated participation, explicit user takeover, pause and resume, independently created sessions, read-only access and preservation of work. Exercise workflow guidance and any implemented helper at their actual supported interfaces. Run pytest, Ruff check and format, and ty as required by project policy. Do not add negative-existence regressions.

Guidance verification should exercise distribution and ignore behaviour through supported interfaces. Evaluate instructional meaning through review; do not assert incidental prose or claim that text checks simulate a live agent.

## Local ignore exceptions

Keep the broad runtime patterns, but when an existing ignore file contains negations, place the managed patterns before existing user rules so user-authored exceptions retain Git precedence. Preserve user-rule order and avoid changing rules when the existing ordering already fulfils the contract. Exercise initialisation and update using Git’s own ignore matching.
