# Summary: More useful agent hand-off context

## Summary

Specle guides agents to maintain useful hand-off context and record lifecycle milestones from durable evidence, so another agent can understand both the current situation and significant events.

## Outcome

First activation, a new delivery and archival are recorded when they occur, with the actual delivery state. Retries avoid duplicating retained milestones.

## What changed

Lifecycle guidance reminds agents to check context at relevant transitions. The hand-off policy encourages concise current focus, decisions, open questions and next steps, and pruning to roughly 8–12 recent milestones.

## Key decisions and limits

Context remains optional, ignored and local to the worktree. Agents continue to own lifecycle updates; Specle does not automatically observe transitions.
