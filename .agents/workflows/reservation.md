---
name: reservation
description: Check and manage change reservations during lifecycle work.
usage: Use when a skill must check, acquire or release reservations for affected changes.
specle_managed: true
specle_version: "1.1.0"
---

# Reservation

## Session identity

A Specle session ID identifies the Specle session. It is an opaque identifier created once for that session and retained across client switches; it is independent of every client conversation, thread or host identifier. Never copy a client-provided identifier into a Specle session ID or infer that the two are equivalent.

Before checking or acquiring a reservation, determine the current worktree's absolute path and run `specle session list`. If the registry contains an association for that worktree, reuse its Specle session ID for the reservation and registration. If no association exists, generate a new opaque Specle session ID and use it consistently for the reservation and registration. If the matching association has no usable Specle session ID, or more than one association matches, stop and report the inconsistency for user-directed repair.

A delegated agent uses its supplied owning Specle session ID rather than creating its own. A different session must follow the reservation policy, including user-directed takeover where required. Report client conversation identifiers separately when relevant.

## Reservation procedure

Before a change-mutating lifecycle operation, run `specle project check <change-name>` for the target and every related change that the operation will mutate. Apply this to selected changes and sidecars as well as explicitly named targets. If project context or ownership is foreign, unknown or unreadable, stop before modifying records, selectors, worktrees, delivery or external systems. Recheck ownership with the applicable change locks before each bounded mutation; do not treat a local selector as proof of ownership. Explicit cross-project definition is handled by the define skill and does not acquire a target reservation.

1. Follow the reservation policy using the owning session identity, including delegated participation. Use the `operation-locks` workflow for the complete affected change set and reread each reservation before acting.
2. Apply the calling skill's specific acquisition, retention or release boundary. When acquisition is required, create an absent reservation or retain one owned by this session; do not silently replace malformed or unreadable records.
3. If another session owns a required reservation, release operation locks, show the owner and stop for explicit user direction. For an approved takeover, reacquire all required locks and reread; take ownership only if the record is unchanged. If it changed, obtain a fresh decision.
4. Release locks before long work, delegation or another skill, and recheck before each bounded mutation. Preserve unrelated reservations.
