# Estimate: Rename changes to specs

## T-shirt size

L

## Breakdown

- Modified files: many across CLI, storage readers, inventory, skills, policies, project guidance, docs, and tests.
- New or moved files: the renamed managed skill and active spec store; no new compatibility service.
- Estimated tasks: five implementation slices.
- Key risks: preserving active records and the selector during the store move, consistent discovery and installation of the renamed skill, and distinguishing generic specs from `kind: change`.

## Confidence

Medium. The user has decided the storage, CLI and skill names and the unreleased compatibility boundary; the breadth of references requires careful auditing.

## Recommendation

Keep as one coordinated change. Stage the local store move with code and skill updates in the same worktree; do not introduce general migration machinery or version bumps. Similar work includes the changes index and state-enum consolidation.
