---
specle_version: "1.1.0"
specle_managed: true
---

# Change operation locks

Use short-term operation locks to coordinate participating skills and processes when changing change records. A lock is not a reservation and does not make multiple file writes atomic.

Before a bounded mutation, identify all changes involved and call `specle lock [--timeout Ns] <change> [<change>...]`. The command waits up to the chosen timeout for acquisition and prints the holder PID only after all requested locks are held. The default duration is 30 seconds; choose a pessimistic duration appropriate for the operation and call `specle unlock <pid>` promptly when finished. The holder exits after the hard lifetime, releasing its OS locks. A caller must finish its updates within that lifetime. Unlock waits for the holder to exit, including when signalling fails; it reports failure if it cannot confirm exit by the holder's expiry plus a grace period. If holder timing is unavailable, unlock uses a bounded fallback. A holder's expiry does not stop or roll back work that outlasts the lock.

Acquire multiple names in lexical order. After acquiring the full set, re-read the protected state before writing. If an operation requiring an existing active change finds it missing or archived, release the locks and report the changed state instead of recreating it. A definition operation may intentionally lock a name that has not yet been created. If another change becomes necessary, release all held locks, acquire the expanded set and re-read again. Never hold locks while waiting for a user decision; after the decision, reacquire and re-read.

Each lock uses `.specle/changes/<change-name>.lock`, a gitignored stable sibling of the change directory. The file's presence does not mean it is locked. Ordinary unlock leaves the file in place. After archival, `sync` releases the individual locks, reacquires exclusive changes and archive collection locks, and rereads the active and archived paths before removing obsolete individual lock files. It reports cleanup failures without modifying archived records. Do not assume that a lock provides rollback for interrupted work.

`specle lock` and `specle unlock` provide the public interface; the internal holder process is not a user-facing command. This protocol does not implement durable reservations or cross-machine coordination.

For collection operations request `--changes`, `--archive`, and/or `--capability` from `specle lock`. The CLI holds collection locks in a fixed order before individual locks and automatically holds the changes collection shared for individual changes. If the set or mode changes, release all locks, acquire the complete set and reread. Never upgrade a held lock or wait for user input while holding locks.

For each bounded operation, acquire the complete required lock set with `specle lock`, reread protected state after acquisition and release with `specle unlock` promptly. If the lock set or mode changes, release all locks, reacquire the full set and reread. Never hold these locks while waiting for a user, running long work or external calls, or invoking or delegating to another skill; reacquire and revalidate before recording results. These are short operation locks, not reservations. Locks for shared records resolve through the control directory and coordinate worktrees that share it. Request `--context` for a bounded context update; it follows the same ordering and release protocol.

A workflow that checks and writes or clears the current-change selector must hold the exclusive changes collection lock for the bounded check-and-update, including any affected change records in the same lock set. Reread the selector after acquiring the lock. Release before user interaction or long-running work and reacquire and revalidate before mutation.
