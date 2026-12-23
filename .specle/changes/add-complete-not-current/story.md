# Complete a change without keeping it current

In a shared remote branch-and-pull-request delivery, implementation and review may be finished while the PR still awaits merge. Today `complete` retains the selected change until final delivery succeeds, preventing another primary change from being activated in the same worktree. Although `complete <change-name>` accepts a non-selected change, it also requires the checkout to match the delivery branch.

The first `complete` should finish the local hand-off, return the worktree to the configured main branch, and clear the matching current selection while retaining the open PR and the change's state for later finalisation. This early release applies to shared remote branch-and-PR delivery; local delivery, with or without a branch, and shared direct delivery require a single completion.

If conflicts or new review findings arise while the PR is open, `activate <change-name>` returns to its existing state and delivery branch so the conflicts can be resolved or the findings triaged and addressed. Update the existing PR branch by pushing, with force-with-lease when appropriate.

`complete <change-name>` must work without selecting that change, regardless of another current change or sidecar. After merge, update the current checkout against the latest remote main: fast-forward or rebase main as appropriate when on main, or rebase the current branch on the updated remote main when on a branch. Preserve current work, selection and sidecars. `sync` should discover changes awaiting post-merge completion, complete eligible work, and if merges occurred fetch and fast-forward local main. When there is a completion record to deliver, `sync` delivers it; when delivery is confirmed and no record remains to be delivered, skip that delivery. The design must account for Git conflicts and worktree restrictions without discarding changes.

## Related work

`add-completeless-support` was originally a broader proposal and was split into smaller changes, several of which have already been delivered. This change addresses a remaining gap in that progression: retain `complete`, allow it to release selected work before the PR merges, and let `sync` deliver a completion record when there is one or skip record delivery once delivery is confirmed. Reconcile the remaining overlap with `add-completeless-support` without assuming a dependency or reimplementing delivered work.

## Verification direction

Exercise PR delivery before and after merge; activation for conflict and review follow-up; named completion with another change and with active sidecars; sync discovery and main update; conflict or blocked checkout recovery; and each single-completion delivery model.
