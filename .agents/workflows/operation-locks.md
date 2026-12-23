---
name: operation-locks
description: Coordinate a bounded operation using Specle locks.
usage: Use when a skill reads and mutates state requiring short operation locks.
specle_managed: true
specle_version: "1.1.0"
---

# Operation locks

1. Use the caller's complete set of change names, collections, modes and suitable timeout to acquire the locks with `specle lock`; wait for successful acquisition and retain the holder PID. Follow the locking policy for ordering and the hard lifetime.
2. Reread protected state after acquisition. If a required existing change is missing, or is archived when the caller requires an active change, release the locks and report the changed state. A caller may explicitly allow archived targets; a definition may intentionally lock a new name. Apply the caller's bounded operation and promptly release the locks with `specle unlock <pid>`.
3. If the required set or mode changes, release everything, acquire the complete new set and reread. Release before user interaction, external calls, long work, delegation or invoking another skill; reacquire and revalidate before mutation. Locks are neither reservations nor rollback.
4. When checking and changing the current-change selector, include the exclusive changes collection lock and affected records in the same set, reread the selector and keep the lock through its update. Preserve the caller's additional lock and stop conditions.
