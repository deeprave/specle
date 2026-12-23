---
name: reservation
description: Check and manage change reservations during lifecycle work.
usage: Use when a skill must check, acquire or release reservations for affected changes.
specle_managed: true
specle_version: "1.1.0"
---

# Reservation

1. Follow the reservation policy using the owning session identity, including delegated participation. Use the `operation-locks` workflow for the complete affected change set and reread each reservation before acting.
2. Apply the calling skill's specific acquisition, retention or release boundary. When acquisition is required, create an absent reservation or retain one owned by this session; do not silently replace malformed or unreadable records.
3. If another session owns a required reservation, release operation locks, show the owner and stop for explicit user direction. For an approved takeover, reacquire all required locks and reread; take ownership only if the record is unchanged. If it changed, obtain a fresh decision.
4. Release locks before long work, delegation or another skill, and recheck before each bounded mutation. Preserve unrelated reservations.
