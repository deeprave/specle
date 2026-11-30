# Design: Add Specle sync

## Overview

Add an async `specle sync` CLI workflow that previews and delivers only spec inventory changes. Keep discovery and rendering read-only, and separate them from the explicitly invoked delivery operation. Integrate spike activation with the same dry-run signal. Extend onboarding to create machine-readable project delivery configuration.

## Delivery configuration

Use `.agents/project/delivery.json` as the CLI authority for the selected `model`, configured default `target_branch` for all models, and `remote` where an upstream is required. Supported models are `upstream-branch` (branch and PR), `upstream-shared` (direct upstream), `local` (local commit), and `local-branch` (local branch and merge). A local-branch configuration can explicitly enable a post-merge upstream push and supply its remote. Optional `branch_prefix` and `merge_method` fields configure sync branch naming and PR merge strategy; absent values use `sync` and `merge` respectively. A sync branch includes a unique dashless UUID. Missing or incomplete required values are actionable errors, not invitations to infer settings. `delivery.md` continues to describe human-facing conventions and must agree with the JSON; onboarding creates or refreshes both from confirmed facts. Keep the configuration unversioned unless the user explicitly approves a versioning decision.

## Discovery and output

Use async Git subprocesses to inspect changes under `.specle/specs/` and `.specle/archive/`, including staged, unstaged and untracked entries and both sides of archive moves. Preserve Git path boundaries and represent additions, revisions, cancellations and moves for display. Associate paths with their spec slug so a dry run can identify changes for an explicitly named spec; choose a clear CLI option during implementation. `--dry-run` only reads and reports the planned inventory and applicable delivery actions, including any configured push. It works even while work is active, does not create a branch, commit, refresh an index, or change external state, and reports blocked or unavailable delivery settings clearly.

## Delivery and safety

Before an actual sync, inspect the selected spec and local sidecar registry and reject active work. Require the worktree to be on the configured default branch for all delivery models, including local direct delivery; otherwise stop before modifying Git state. Otherwise include all changes under the two inventory directories without interpreting spec kinds or statuses. Show the exact proposed records and delivery actions. Honour project authorisation and require explicit direction for external writes where needed.

Create only the intended inventory commit while preserving unrelated staged, unstaged and untracked work. Use path-scoped Git operations and isolate the commit from unrelated index entries; if overlapping staged and unstaged edits, branch switching or another condition cannot be handled without disturbing work, stop with a precise explanation. Archive moves include both the deleted active path and added archive path. Do not mutate a selector or context. On actual sync or sync check, remove and report sidecar registry entries only when the corresponding spec directory no longer exists; preserve existing entries using a temporary sibling and atomic replacement, and block on them. Dry-run remains read-only. Cancellation and other workflows that move a sidecar out of the active directory clean up its matching local selector and registry entry, with retryable cleanup.

Run the selected configured model: local commit; local branch and merge, optionally pushing its target; direct upstream; or branch and PR. Respect configured targets and branch guards. For a sync PR, request auto-merge by default; if the request fails, retain the PR and report the reason so the user can finish delivery. Implement a provider-specific PR operation only where the configured environment supports it; report unsupported or missing capabilities without guessing. Ensure errors report the actual phase and do not falsely claim delivery. Handle resumption without discarding user work.

For PR delivery, select the repository from the configured Git remote's first effective push URL; Git may push to other configured destinations as usual. Persist the credential-free repository identity, branch, PR reference, remote and target in ignored worktree-local `.specle/sync.json`; do not copy the push URL, which may contain credentials. If writing the record fails after PR creation, expose the error and traceback for manual recovery. Remain on the sync branch after opening the PR. `sync --check` requires no selected active spec or active sidecar and reports open, merged or closed state. Remove the record for a closed unmerged PR; after a merge resolve the remote's current push URL, confirm its repository identity matches the record, fetch it, update the local default branch and delete the record only after finalisation succeeds. Local and shared models finalise immediately after their merge or push. Return to the default branch after delivery and use a shared stash and restore sequence when switching, preserving staged, unstaged and untracked work and handling errors consistently.

Reuse existing selector, registry, validation and atomic-file helpers instead of duplicating those operations. Keep `target_branch` non-optional after configuration parsing and check unresolved Git conflicts before reporting staged/unstaged overlap. Document that skill operations assume a worktree-root context without tying Specle paths to the Git repository location. Align lifecycle guidance with sync's missing-sidecar cleanup and authorised finalisation stash/restore.

## Activation integration

Update the packaged and installed `activate` guidance to use the dry-run signal for the named spike, while retaining its clean-worktree and committed-target checks. If the prerequisite is not met, present the user’s choices under the existing spike activation workflow. Keep the signal reusable for future worktree activation without adding that feature now.

## Verification

Use disposable repositories to exercise additions, revisions, archive moves, active-work guards, named-spike dry runs, unrelated staged and unstaged changes, and each supported delivery route. Assert dry-run leaves local and remote state unchanged; exercise failing and interrupted paths without external production writes. Run project quality gates and verify onboarding output semantically without brittle literal-document tests.
