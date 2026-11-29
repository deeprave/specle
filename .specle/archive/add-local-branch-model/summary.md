# Summary: Local branch delivery

## Summary

Specle supports delivering work from a local feature branch without requiring a pull request, with an optional upstream push after the local merge.

## Outcome

Projects can choose a local branch workflow while keeping branch identity explicit and retaining user control over unrelated work.

## What changed

Commit and completion guidance now cover recording a local branch, archiving on that branch, merging into the configured target and resuming a failed upstream push. Onboarding offers both local-branch models, and project guidance records established and unestablished onboarding topics.

## Key decisions and limits

Obstructing tracked work is left to the user to include, stash or revert. The workflow does not create a pull request, automatically stash work or delete the delivery branch.
