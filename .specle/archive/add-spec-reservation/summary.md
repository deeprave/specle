# Summary: Spec reservations

## Summary

Specle supports session-owned reservations for ongoing work on a spec, so other sessions can see ownership and ask the user before taking it over.

## Outcome

Reservations remain with paused work and can be released when work is finished. Read-only inspection remains available.

## What changed

Reservation records live inside spec directories. Delegated agents participate on behalf of their owning session, while separately opened sessions retain their own identity. Local ignore rules preserve existing exceptions, and pause and cancellation use simpler local records.

## Key decisions and limits

Reservations coordinate sessions sharing the same Specle directory and operation-lock domain. Separate worktrees with independent Specle directories do not share reservations.
