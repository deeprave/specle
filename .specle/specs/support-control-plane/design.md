# Design: Shared Specle control plane

## Overview

Resolve authoritative Specle data separately from per-worktree runtime state. Each worktree may name a shared control directory in its ignored `.specle/specle.dir`; reservations remain managed by skills using session identity. The existing operation-lock mechanism coordinates access to shared records.

## Directory resolution

| Situation | Control directory |
| --- | --- |
| Current worktree has `.specle/specle.dir` | Its path, resolved relative to that worktree when necessary |
| Conventional linked worktree has no binding | Main worktree binding, or its `.specle/` |
| Git metadata is stored separately | Configure the linked worktree’s `.specle/specle.dir` manually |
| Root worktree has no binding | Root worktree's `.specle/` |
| Git is not initialised and there is no binding | Current project directory's `.specle/` |

Determine whether the current checkout is the main worktree by comparing its resolved Git directory with the common Git directory. For the main worktree, use Git’s `--show-toplevel`. A conventional linked worktree uses the main worktree’s binding or default; when Git metadata is stored separately, the linked worktree must be bound manually. A binding names the control directory itself; never append `.specle`. Absolute and relative paths, arbitrary directory names, and symlinks are supported. A new session worktree receives an absolute binding before resolving its reservation and activation.

## Architecture

The shared path-resolution contract must be used by CLI operations and managed skills. The control directory owns `specs/`, `archive/`, `capability/`, per-spec reservations, the session registry in `sessions/`, and `context.json`; the worktree's `.specle/` owns its `current-change`, `current-sidecars` and local runtime state. The existing `SpeclePaths` currently derives both categories from one workspace root and needs a coherent replacement or extension. Existing direct `.specle` paths in skills and CLI operations must be audited.

Shared spec and collection locks must resolve to the same control directory for every participant. Selector updates remain worktree-local. Shared context updates must acquire `specle lock --context` in the resolved control directory, reread the latest record, apply the bounded update, and release the lock before interaction or other long work. The CLI and managed skills must resolve the control directory consistently for this and other shared operations. Preserve the existing lock ordering and restart acquisition when the set changes.

Before opening a new session, the originating session checks the spec’s reservation under its short operation lock and handles an existing reservation according to the user-directed reservation policy. After the worktree binding is established, the new session uses its own identity and rechecks and acquires the reservation during activation; the originating session does not pass its ownership to the new session. Session creation must establish the new worktree binding, obtain or pass the new session's identity, reserve the spec and activate it in that worktree. Move the existing session registry into the Git-ignored `sessions/` directory under the resolved control directory, with one `<spec>.json` record per registered spec and its worktree session. Enforce one worktree association per spec and one association per worktree. Commands that traverse multiple session records, including listing, registration and removal, acquire the shared `sessions/.lock` while traversing. Preserve session commands without migrating old combined registry records. Bound worktrees use this shared registry and its coordination. Session associations and reservation records remain separate concerns; no separate project registry is introduced. Further contention and multi-project concerns remain for the separate session-registry investigation. Activation registers the main session when a change or standalone sidecar is activated. Sidecars activated alongside a change use that session association rather than creating another record; each spec retains its own reservation. Retain the session association when the spec is paused, completed or cancelled; remove unneeded associations through `session clean`. For the main worktree, it removes only an unneeded association and leaves the checkout intact; for an additional worktree it removes a safely disposable checkout and its association.

## Shared lifecycle and delivery

Lifecycle skills from activation through completion must resolve authoritative records against the control directory. Git operations for shared records, including `syncspecs`, use the repository containing that directory rather than assuming the current worktree contains the records; report when the required Git operation cannot proceed. For an out-of-worktree control directory, completion can follow the current full-completion default without pushing an additional spec commit. Archiving specs becomes the responsibility of `syncspecs`. For a separate control checkout, `syncspecs` follows the configured delivery model, including its starting-branch requirements. A branch-and-PR model uses the configured default branch, a delivery branch and a PR for control records when the model requires them.

## Terminal spec reporting

Unarchived `complete` and `cancelled` changes and sidecars remain visible in `specs` and `specle specs`. Complete records use `complete` until `.completed.json` exists, then `syncspecs`; cancelled records use `syncspecs`. Show known concurrent sidecars as dependency context on their change, using the local active sidecar registry for the selected change and recorded historical relationships, without changing stored dependencies; an authoritative pause record continues to take precedence.

## Errors and reporting

Use the binding as an actual directory path, including through symlinks. Report a binding or operation that cannot be resolved or accessed without substituting a different control directory. Session listing is an exception: a missing control or sessions directory reports no sessions. Preserve existing user data and show the actual local or shared location when it helps diagnose an operation. The exact user-facing diagnostics and transition handling remain to be designed alongside session-registry operations.

## Capability impact

- **Modified: Worktree hand-off context** — context becomes shared in a bound control directory and coordinated with short locks.
- **Modified: Spec operation locking** — authoritative records and their locks share the resolved control directory; selectors remain local.
- **Modified: Spec reservations** — per-spec records become available through shared control paths; skills still own reservation data.
- **Modified: Isolated sessions** — new session worktrees receive the binding, reserve their target and activate it; registry entries are keyed by spec.
- **Modified: Delivery and completion**, **Capability records** and **Spec inventory and status** — completion applies capability changes and `syncspecs` archives and synchronises shared records.
- **Modified: Spec lifecycle and planning** and **Managed skill distribution** — skills and relevant CLI operations resolve local and authoritative paths consistently.

## Verification strategy

Use isolated Git worktrees and a non-Git project to verify fallback and explicit binding, root binding inheritance, relative and absolute paths, symlinks and arbitrary directory names. Verify local selector isolation, shared records and locks, concurrent context updates, session binding and activation, per-spec session associations, shared registry access, and the existing reservation and registry contracts. Run project quality gates. Do not add negative-existence regressions.

## Data and command interfaces

`.specle/specle.dir` contains the complete control-directory path. The existing session association fields remain available in `sessions/<spec>.json`; new associations use the per-spec format without migrating old combined registry records. `specle lock --context` uses the existing lock holder, timeout, acquisition ordering and unlock contract. CLI and skill output should identify the affected spec, worktree or control directory when reporting an action or failure.

## Review follow-up

Apply missing-binding fallback to empty `specle.dir` files. Resolve pending review work before commit even when a delivery already exists or no reply is pending. Pause status recovery must account for shared records outside the worktree and the repository containing the saved record; duplicate diagnostics use actual resolved paths.

## Recovery and delivery follow-up

Keep worktree refs in the recorded worktree repository; obtain status evidence for a separate control directory without assuming that worktree refs exist in the control repository. Stage pause records as temporary siblings of their destination. Represent archival readiness by `.completed.json` after successful final delivery, with retry through `complete` if absent; cancellations remain separate. Use the same ignore-file lock for all cooperating writers of a physical file, reread under lock and update its contents in place. Preserve valid symlink support, distinguish broken binding and Git metadata failures, and do not change accepted manual worktree binding limitations.

Successful spike completion clears only the matching worktree-local selection after recording completion readiness, leaving other selections untouched.
