# Estimate: Add Specle sync

## T-shirt size

L

## Breakdown

The work spans Git inventory discovery, safe path-scoped commits that preserve the index and working tree, delivery-model orchestration, a read-only dry run and spike activation integration. Multiple delivery modes and real Git worktree scenarios increase the integration surface.

## Confidence

Medium: the scope is clear, but the CLI currently has no machine-readable representation of project delivery policy.

## Recommendation

Design before implementation. Resolve how the CLI obtains the delivery model and target before finalising the delivery architecture; prose project guidance is not a reliable programmatic contract. Preserve unrelated work, avoid implicit external writes and exercise representative delivery models in disposable Git repositories.

## Similar past work

The completed local-branch delivery and spike activation changes provide workflow context; `add-specle-reconcile` separately concerns recovery of inconsistent records.
