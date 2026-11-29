# Design: Add local branch model

## Overview

Extend the existing delivery policy and lifecycle skills with two project-configured models: local branch delivery, and local branch delivery followed by a configured upstream push. Both use an explicitly recorded feature branch and target branch. The PR model and existing direct delivery models retain their current behaviour.

## Commit and completion

`commit` records the implementation branch and commit using the existing non-PR delivery evidence. Correction loops remain on that branch and update its recorded delivery evidence. `complete` checks the recorded branch, archives the eligible delivery set and matching dependency updates on that branch, commits the finalisation, then switches to the configured target and performs a normal Git merge. No PR identity or self-referential final commit hash is added to the archive.

For the local-only branch model, successful local merge is the final delivery event. For the upstream variant, push the merged target to its configured upstream after the merge; a successful push is its final delivery event. Keep the selector until that model's final event succeeds.

## Existing work and failures

The user explicitly chose to follow the existing branch-and-PR practice for unrelated tracked work, keeping any decision to include, stash or revert it with the user. If Git can switch without disturbing it, proceed; if a switch or merge would disturb it, stop and leave it untouched. The user decides whether to include, stash or revert that work. Do not automatically stash, discard or move it. Merge conflicts remain in Git for the user to resolve; do not reset, force or automatically delete branches.

For a failed or rejected upstream push, report the failure and retain the selector. On an explicit `complete` resumption, use the recorded delivery identity, configured model and Git state to establish whether the archival merge already reached the target, then retry only the missing push. If the phase cannot be established safely, report the uncertainty and stop rather than re-merge or rewrite the archive. Do not add a separate tracking store.

## Contracts and reporting

Use existing branch and implementation-commit evidence for non-PR delivery and project configuration for the model and target. Keep all existing schema identifiers; do not introduce a schema or API version change. Runtime validation must recognise the local branch evidence without weakening existing delivery validation. Report the completed phase, any blocked operation and the specific next action.

## Verification

Automated coverage checks that runtime validation accepts branch-and-commit evidence for a local feature branch. Local merge, conflict and push-retry mechanics were exercised separately in disposable Git repositories. These exercises do not execute the agent-driven skill workflow end to end; that workflow has not been tested end to end. Preserve existing PR and direct-delivery behaviour and run the project quality gates.
