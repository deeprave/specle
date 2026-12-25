# Design: stage capability changes until delivery

## Overview

Keep each existing capability document as the home of confirmed content. Append a `## Pending changes` addendum at the end when needed, with a `### <change-name>` section for each contributing change. Content before the addendum is confirmed; a document without an addendum remains valid and confirmed. Each section describes implemented additions, modifications, removals and conflicts against the named capability using ordinary Markdown. Do not present planning-only proposals as implemented work. Preserve user-authored material and stop for user direction if an existing document cannot be distinguished safely from the managed addendum.

## Architecture

A managed `capability-merge` workflow uses the existing `control-directory`, `operation-locks` and `capability-snapshot` workflows. Its caller supplies the change and operation: stage implemented work, reconcile delivered work, or remove cancelled work. It resolves affected capability documents from the change's proposal and actual implementation, rereads them under the capability and affected-change locks, and performs bounded updates. Installed and blueprint copies must match.

- **Stage:** after implementation has produced observable behaviour, add or refresh only that change's pending sections. The workflow may be called by applicable build or delivery skills; refresh at completion before releasing the change. Preserve confirmed content and other pending sections. If the implementation or ownership is unclear, report it instead of guessing.
- **Reconcile:** after work reaches the configured default branch, reread confirmed content and all pending sections. Reconcile the delivered change's section against both the current confirmed content and the other staged additions. Resolve conflicts before updating confirmed content; remove only the delivered section after the confirmed update succeeds. Remove the addendum heading if it has no remaining sections.
- **Cancel:** remove only the cancelled change's pending sections and any now-empty addendum heading. Preserve confirmed content and the sections of other changes.

A direct delivery to the default branch is eligible for reconciliation after its configured delivery succeeds. Branch work is eligible only after it reaches the default branch; merging to an intermediate branch is insufficient. A closed unmerged PR retains its section while the change is active. Follow-up work updates its section to reflect what is implemented; it does not automatically confirm the new work because an earlier PR merged. Preserve current delivery evidence and use the configured model rather than inferring final delivery.

Integrate the workflow at relevant build, commit, complete, cancel and sync boundaries without assigning archival to anything other than `sync`. `distil` continues to prepare a proposal; it does not claim planned work has been implemented. Include guidance for readers to distinguish staged sections from confirmed content. No new CLI command, separate archive skill, digest ledger, legacy archival mode or multi-repository change model is required.

## Data and error handling

The addendum and its change headings are Markdown in each capability file. Change names use the existing naming policy. Updates are idempotent by capability and change name, retain unrelated content, and use recoverable preimages across affected files. If ownership, delivery state, implementation evidence or conflict resolution is ambiguous, retain confirmed and pending content and report the specific issue. Release locks before user interaction; reacquire and reread before applying the decision. If an update fails, preserve recovery information and do not report finalisation.

## Capability impact

- **Updated: capability records** — distinguish confirmed content from per-change pending additions, updates, removals and conflicts.
- **Updated: delivery** — reconcile staged changes when delivery reaches the default branch.
- **Updated: workflow** — stage implemented work, refresh follow-up and remove cancelled pending sections while retaining current sync archival.

## Verification

Check unannotated documents; staging and updating a section; multiple changes, conflicts and incremental reconciliation; direct and branch delivery, including intermediate branches; closed unmerged PRs and cancellation; retries; and preservation of unrelated content. Verify installed and blueprint workflow guidance and documentation. Use supported behaviour checks and project quality gates; do not add tests for removed interfaces.

## Checkout and sidecar recovery

Extend the existing checkout-preservation workflow to snapshot affected capability files as well as change directories, with capability and change locks, index protection, collision checks and retained recovery copies on failure. Cancellation removes pending sections for the target and each sidecar actually reset before removing the pause records, links or registry entries that identify those sidecars. It preserves separately developed sidecars and recoverable preimages; cleanup failure leaves the identifying records available for retry.

Cancellation applies checkout preservation to its cleaned capability files when switching branches, retaining the removal of cancelled sections and preserving independent destination content and retry evidence.

During cancellation, retain the sidecar identification records until the checkout switch and restoration succeed, then reset and unlink the affected sidecars. No separate recovery record is introduced.

## Partial delivery and detached sidecars

On partial delivery, reconcile only effects established as delivered and retain the remaining effects in that change’s pending section; remove the section only when nothing remains pending. Before a paused sidecar is detached and restarted fresh, remove its pending sections while its pause record and parent link still identify it; preserve recovery data if cleanup fails.

## Earlier delivery during follow-up

Completion and sync can reconcile capability effects from an evidenced earlier delivery when that work has reached the default branch, even while later work remains active. Inspect recorded current or previous delivery evidence and reconcile only evidenced effects. Keep the follow-up status, reservation, selection, branch, pending intent and undelivered content unchanged; do not record final completion or archive the change. Respect reservation ownership and existing sync preflight.
