# Summary: Independent spec sessions

## Summary

Specle supports starting and inspecting independent sessions for named specs in separate Git worktrees, so work can proceed without displacing the current session.

## Outcome

Sessions can be associated across clients through a shared local registry, and disposed worktrees can be cleaned up without removing unrelated work or conversations.

## What changed

The `session` skill guides session creation, listing and worktree cleanup. A locked, atomically updated registry records known session and worktree associations. Cleanup checks the checkout and preserves an association if it changes during removal.

## Key decisions and limits

Session creation uses host capabilities where available and provides host-specific guidance where an agent-callable operation is unavailable. Registry associations do not establish whether a conversation is active.
