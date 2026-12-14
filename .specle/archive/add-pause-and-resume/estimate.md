# Estimate: Add pause and resume for changed active work

## T-shirt size

L

## Breakdown

- New files: approximately 3–7, including `pause-spec`, marker/schema support and focused recovery helpers where justified.
- Modified files: approximately 25–35 across lifecycle/routing, record discovery, status/inventory reporting, selector and sidecar policy, installed skills and blueprints, initialisation, and disposable-Git tests.
- Estimated tasks: 8.
- Key risks:
  - Marker-backed normal suspension must coexist with spike `status: paused` without changing the normal member lifecycle status.
  - Group formation depends on durable `first_build_at`, reciprocal sidecar relationships and local registry state; unbuilt sidecars must release safely.
  - The marker must be reportable when full untracked records are preserved in an optional protected ref, while retaining interactive recovery for incomplete state.
  - Resume combines refreshed delivery-target resolution, branch rebase and optional exact-ref application, each with user-directed conflict recovery.
  - Primary-worktree-only scope and deferred locking must remain explicit; do not accidentally claim alternate-worktree or concurrent-operation support.

## Confidence

Medium. Existing paused-spike and stash-recovery work offers patterns, but marker-backed lifecycle presentation and grouped sidecar recovery require coordinated changes across skills, runtime and tests.

## Recommendation

Proceed through full design and task reconciliation. Preserve the explicit boundaries: unchanged status records, primary-worktree-only operation, remote `origin/main` refresh, interactive marker repair, and deferred locking in `add-spec-locking`.

## Similar past work

- `allow-define-spike` introduced paused spike records, WIP rebasing and conflict recovery.
- `fix-completion-stash` established that ignored files should not be broadly swept into stashes.
- `add-syncspecs-skill` established recoverable stash handling that preserves unrelated work.
