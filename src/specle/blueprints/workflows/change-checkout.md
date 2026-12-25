---
name: change-checkout
description: Preserve a change directory when changing or updating a Git checkout.
usage: Use when completion or reactivation must switch or update a checkout while retaining an active change directory.
specle_managed: true
specle_version: "1.0.0"
---

# Preserve change records across a checkout update

Use the `control-directory` and `operation-locks` workflows. Apply this procedure only to the affected change and jointly delivered sidecar directories in the repository whose checkout is switching, fast-forwarding or rebasing. A separate control directory that is not affected by the operation needs no copying. Preserve all other work and the Git index.

1. Inspect the current and destination branches, the affected paths and their staged, unstaged, untracked and ignored contents. If affected paths have staged changes, or if an existing destination record cannot be reconciled without overwriting independent work, stop and report the obstruction. Never clear or reset the index.
2. Acquire the complete affected change lock set with a suitable lifetime for the bounded local operation. Under those locks, copy each entire directory, including ignored files, user-owned references and symlinks, to a unique temporary location outside the checkout. Verify that the snapshot preserves the directory contents. Keep the locks through the local clear, checkout update and restoration when bounded; release before user interaction or external work. If locks must be released or expire, reacquire the full set and revalidate before further mutation. Keep the snapshot until restoration succeeds; report its location on failure.
3. Recheck the affected records and the operation's preconditions. Temporarily clear only the working-copy paths in those directories that obstruct the operation, using their current-branch tracked contents where needed. Do not clear any path unless its exact content is safely present in the verified snapshot. Do not touch unrelated files or staged changes. Attempt the switch, fast-forward or rebase without force.
4. Restore the snapshot into the affected directories only after checking that no independent destination or concurrent content would be overwritten. The known tracked contents just checked out from the recorded delivery branch or merged target are an expected baseline; do not treat a different existing record or local edit as that baseline. Preserve all copied files, including ignored and user-owned files, and verify the restored contents. If the operation fails, restore the snapshot in the original checkout when safe; preserve any in-progress rebase or conflict. If either the operation or restoration fails, retain the snapshot, report the actual checkout and recovery location, and stop. Remove the snapshot only after successful verification.

Do not use this workflow to replace an existing different change record, discard conflicts, or reconstruct missing work. If the safe preconditions cannot be established, retain the original state and ask the user how to proceed.
