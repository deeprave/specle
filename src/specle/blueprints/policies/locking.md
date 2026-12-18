---
specle_version: "1.1.0"
specle_managed: true
---

# Spec operation locks

Use short-term operation locks to coordinate participating skills and processes when changing spec records. A lock is not a reservation and does not make multiple file writes atomic.

Before a bounded mutation, identify all specs involved and call `specle lock [--timeout Ns] <spec> [<spec>...]`. The command waits up to the chosen timeout for acquisition and prints the holder PID only after all requested locks are held. The default duration is 30 seconds; choose a pessimistic duration appropriate for the operation and call `specle unlock <pid>` promptly when finished. The holder exits after the hard lifetime, releasing its OS locks. A caller must finish its updates within that lifetime. Unlock reports whether the holder was signalled; it does not assert that the process has already exited.

Acquire multiple names in lexical order. After acquiring the full set, re-read the protected state before writing. If an operation requiring an existing active spec finds it missing or archived, release the locks and report the changed state instead of recreating it. A definition operation may intentionally lock a name that has not yet been created. If another spec becomes necessary, release all held locks, acquire the expanded set and re-read again. Never hold locks while waiting for a user decision; after the decision, reacquire and re-read.

Each lock uses `.specle/specs/<spec-name>.lock`, a gitignored stable sibling of the spec directory. The file's presence does not mean it is locked. Ordinary unlock leaves the file in place. Archiving leaves the file in place. `syncspecs` removes obsolete individual lock files only while it holds exclusive collection locks, reporting failures without modifying archived records. Do not assume that a lock provides rollback for interrupted work.

`specle lock` and `specle unlock` provide the public interface; the internal holder process is not a user-facing command. This protocol does not implement durable reservations or cross-machine coordination.

For collection operations request `--specs`, `--archive`, and/or `--capability` from `specle lock`. The CLI holds collection locks in a fixed order before individual locks and automatically holds the specs collection shared for individual specs. If the set or mode changes, release all locks, acquire the complete set and reread. Never upgrade a held lock or wait for user input while holding locks.

For each bounded operation, acquire the complete required lock set with `specle lock`, reread protected state after acquisition and release with `specle unlock` promptly. If the lock set or mode changes, release all locks, reacquire the full set and reread. Never hold these locks while waiting for a user, running long work or external calls, or invoking or delegating to another skill; reacquire and revalidate before recording results. These are short operation locks, not reservations. Locks for shared records resolve through the control directory and coordinate worktrees that share it. Request `--context` for a bounded context update; it follows the same ordering and release protocol.

A workflow that checks and writes or clears the current-change selector must hold the exclusive specs collection lock for the bounded check-and-update, including any affected spec records in the same lock set. Reread the selector after acquiring the lock. Release before user interaction or long-running work and reacquire and revalidate before mutation.
