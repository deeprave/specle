# Add pause and resume for changed active work

Specle currently pauses only spikes. Normal work and started sidecars need suspension without cancellation, delivery, or an artificial lifecycle-status change, especially when post-activation or pre-Build discussion changes direction.

Add `pause-spec` for selected normal work in the primary worktree. Suspension is represented by ignored per-spec `.paused.json` markers, not `status: paused`. Markers are atomically published from temporary `.pause.json`, preserve unchanged lifecycle state, record optional protected refs and parent-sidecar recovery data, and permit clean no-stash pauses.

Change markers name paused `sidecars`; associated sidecar markers name their `change`. Without an active change, at most one sidecar may be registered, and activating a change remains possible without automatically associating that sidecar.

The selected parent and each `current-sidecars` entry with `first_build_at` suspend together. The parent alone owns any protected ref; grouped sidecar markers retain `stash_ref: null`. Registered unbuilt sidecars are released to independent activity. `activate <parent>` restores its frozen remaining group, while `activate <sidecar>` detaches that sidecar, removes its marker, and resumes it fresh without reading or applying the parent ref. The old historical delivery link is removed when the change status is restored. A sidecar relationship is first recorded when that sidecar builds and is historical delivery-linking metadata, never membership authority.

Each paused sidecar marker contains its own status and fresh starting spec so it can be re-created without the parent ref. A change marker records detached sidecars for recovery; their separate work takes precedence when the change is resumed, including when Git reports no textual conflict.

For a clean branch pause, the marker and recorded branch identify the paused work regardless of the default-branch status. Restore the branch and its lifecycle state without an activation-status allowlist. If a recorded protected ref is missing, resumption is unrecoverable: prominently report the lost work and restart as a brand new spec.

Explicit cancellation handles active or paused changes without activation. It uses pause-like inspection to distinguish related work, asks about ambiguous mixed changes, preserves unrelated work and resets affected sidecars to defined while retaining their specs and plans. It removes associated refs, branches, links and pause data before archiving.

Resume refreshes `origin/main` for remote models or uses the current configured local target, rebases non-default work before optional exact-ref application, and leaves conflicts for user-directed recovery. It is primary-worktree-only; cross-worktree coordination is deferred to `support-control-plane`, and locking to `add-spec-locking`.

## Verification direction

Exercise clean and stashed suspension, shared parent-sidecar marker reporting across applicable CLI surfaces, parent-owned membership, unbuilt-sidecar release, selector/registry restoration, worktree scope, target refresh/rebase, no-stash resumption, conflict recovery, marker diagnosis and unrelated-work preservation. Retain spike semantics and run project quality gates.
