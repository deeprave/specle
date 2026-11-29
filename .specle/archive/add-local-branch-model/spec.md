# Add local branch model

## Problem

Developers often use local feature branches as isolated temporary work areas even when they do not want a remote branch or pull request. Specle has no delivery model for that workflow: direct delivery commits to `main`, while branch delivery assumes a remote review request.

## Goal

Define local-branch delivery, where work is committed and reviewed on a recorded local branch and `complete` archive-finalises then merges it into local `main`. Define local-branch-with-upstream separately, where that merge is followed by a resumable push of `main`.

## Direction

Extend delivery policy, lifecycle guidance, commit and complete instructions, runtime validation, schema only where a constrained record contract needs it, documentation, and tests. Preserve explicit branch identity, normal Git merge/conflict behaviour, the existing branch-and-PR handling of unrelated tracked work, leaving inclusion, stashing or reversion to the user, and narrow selector cleanup. Do not infer branches, create PRs, or delete branches.

## Verification

Automated coverage checks branch-and-commit evidence. Local merge, conflict and push-retry mechanics were exercised in disposable Git repositories; the agent-driven workflow has not been exercised end to end. Project quality gates and installed/blueprint validation apply.
