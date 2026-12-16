# Summary: Short-term Specle operation locks

## Summary

Specle provides short-lived locks so participating agents and processes can coordinate changes to spec records and inventory collections.

## Outcome

A caller can lock one or more specs or request exclusive access to the specs, archive, and capability collections. The caller receives a process identifier after the requested locks are acquired and can release them when the operation finishes.

## What changed

Locks use a consistent acquisition order for coordinated operations. Skills use bounded locks around protected record updates, and inventory synchronisation removes obsolete spec lock files while holding the collection locks.

## Key decisions and limits

Locks have a hard lifetime and do not roll back interrupted work. They coordinate participating processes in one worktree; durable reservations and coordination across worktrees are separate concerns.
