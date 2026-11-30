# Summary: Synchronise Specle inventory

## Summary

Specle can deliver pending spec and archive records independently through the configured project delivery model.

## Outcome

Teams can publish inventory changes without including unrelated worktree changes in the inventory commit.

## What changed

The `specle sync` command previews or delivers inventory changes, tracks pull-request delivery and finalises it after merge. Onboarding records delivery settings, spike activation can inspect relevant pending records, and sidecar cleanup keeps worktree-local registrations consistent.

## Key decisions and limits

Sync requires no selected spec or active sidecars and starts delivery from the configured default branch. Pull-request delivery currently uses GitHub.
