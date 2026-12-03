# Summary: Establish initial agent guidance

## Summary

Specle initialisation establishes a discoverable instruction chain so agents can find the project workflow, policies, steering, guidance and skills.

## Outcome

Fresh projects receive root and shared agent entrypoints, while existing instruction files retain their content and receive missing guidance. The shared entrypoint prompts users to run onboarding when project guidance is absent.

## What changed

When Claude use is indicated, setup establishes a Claude-readable entrypoint and init and update create missing links to managed skills. Existing destinations and user-authored instructions are preserved. The `syncspecs` skill also tells users how to finalise a merged synchronization request.

## Key decisions and limits

Managed installation completes before the separate bootstrap phase. Unreadable or incomplete instruction documents are reported for correction.
