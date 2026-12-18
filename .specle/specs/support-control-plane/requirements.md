# Requirements: Shared Specle control plane

## Requirement 1: Resolve the control directory

1. Each worktree SHALL support a Git-ignored `.specle/specle.dir` containing a path to the control directory itself. An empty binding SHALL be treated exactly as a missing binding.
2. Absolute paths SHALL be supported and recommended; relative paths SHALL resolve against the current worktree root.
3. The path SHALL be used as supplied, without appending `.specle`; the control directory may have any name and may be reached through symlinks.
4. The main worktree SHALL use its Git top-level directory to resolve its binding or default `.specle/`, including when the Git directory is separate. A conventional linked worktree without a binding SHALL inherit the main worktree’s binding or default `.specle/`. When Git metadata is stored separately, configure the linked worktree’s `.specle/specle.dir` manually. When Git is not initialised, use the current project directory’s `.specle/`.
5. Specs, archives, capabilities and the session registry in Git-ignored `sessions/` SHALL resolve against the control directory. Shared `context.json` SHALL also resolve there. `specle lock --context` SHALL acquire its short operation lock under the existing protocol and ordering; callers SHALL lock, reread and update it as a coordinated operation. CLI operations and managed skills SHALL resolve and use the control directory where appropriate.
6. `current-change`, `current-sidecars`, and other worktree-local runtime data SHALL remain in the current worktree's `.specle/`, with the same local ignore rules.
7. Specle-managed skills and relevant CLI operations SHALL use consistent location-resolution rules.

## Requirement 2: Sessions and registry

1. Move the shared session registry into the control directory’s Git-ignored `sessions/` directory, storing each registered spec and its worktree session in `<spec>.json`. Enforce one registered worktree association per spec and one association per worktree. Commands that traverse multiple session records, including listing, registration and removal, acquire the shared `sessions/.lock` while traversing. Preserve session commands without migrating old combined registry records. Do not introduce a separate project registry; keep session registration distinct from reservation ownership. Activation registers the main session when a change or standalone sidecar is activated. Sidecars activated alongside a change use that session association rather than creating another record; each spec retains its own reservation. Retain the session association when the spec is paused, completed or cancelled; remove unneeded associations through `session clean`. For the main worktree, it removes only an unneeded association and leaves the checkout intact; for an additional worktree it removes a safely disposable checkout and its association.
2. Before opening a new session, the originating session SHALL check the spec’s reservation under its short operation lock and handle an existing reservation according to the user-directed reservation policy. When `session` creates a Git worktree, it SHALL establish that worktree's `.specle/specle.dir` containing the absolute control-directory path; the new session SHALL recheck and acquire the reservation using its own identity and activate the spec there.
3. The binding SHALL be established before shared-path resolution for reservation and activation, and the originating worktree's local selection and runtime state SHALL be preserved.

## Requirement 3: Reserve active specs

1. Reservations SHALL remain owned and managed by skills using session and delegated-agent information; the CLI SHALL NOT own or populate reservation records.
2. Per-spec reservations SHALL reside with their authoritative spec in the control directory. The existing short-lock protocol SHALL coordinate reservation updates across participants sharing that control directory.
3. Starting a spec SHALL check or acquire its reservation. An existing reservation held by another session SHALL be reported, and takeover SHALL require explicit user direction.
4. Linked sidecars remain independently reserved specs; a linked delivery set SHALL have one owning session across its parent and participating sidecars.
5. Commit and complete SHALL check ownership of every participating reservation before their first authoritative control-plane mutation.

## Shared lifecycle and delivery

Lifecycle skills from activation through completion must resolve authoritative records against the control directory. Git operations for shared records, including `syncspecs`, use the repository containing that directory rather than assuming the current worktree contains the records; report when the required Git operation cannot proceed. For an out-of-worktree control directory, completion can follow the current full-completion default without pushing an additional spec commit. Archiving specs becomes the responsibility of `syncspecs`. For a separate control checkout, `syncspecs` follows the configured delivery model, including its starting-branch requirements. A branch-and-PR model uses the configured default branch, a delivery branch and a PR for control records when the model requires them.

## Terminal spec reporting

Unarchived `complete` and `cancelled` changes and sidecars remain visible in `specs` and `specle specs`. Complete records use `complete` until `.completed.json` exists, then `syncspecs`; cancelled records use `syncspecs`. Show known concurrent sidecars as dependency context on their change, using the local active sidecar registry for the selected change and recorded historical relationships, without changing stored dependencies; an authoritative pause record continues to take precedence.

## Requirement 4: Preserve control-plane scope

1. The control plane SHALL remain an ordinary writable checkout and SHALL NOT impose branch restrictions beyond those required by the configured delivery model.
2. This change SHALL NOT introduce a bare repository, a Python workspace, or cross-machine coordination.
3. Control-record delivery SHALL follow the configured delivery model, including branch and pull-request handling when that model requires it.

## Verification direction

Exercise standalone and shared worktrees, relative and absolute bindings, symlinks, arbitrary control-directory names, shared authoritative paths and locked context updates, local selectors, new-session binding/reservation/activation, and shared access to the per-spec session registry. Verify relevant managed skills and CLI operations resolve the correct path.

## Review follow-up routing

Outstanding review follow-up, including an incomplete accepted dispatch without pending replies, SHALL route to `resolve` before `commit`.

## Recovery and delivery readiness

Check pause refs in the repository of the worktree recorded by the pause record, and recover saved status across distinct project and control repositories. Create pause temporary files in the destination spec directory. Report an unavailable explicit control directory, a dangling binding symlink, and Git metadata failures without treating them as an empty inventory or non-Git project; preserve the missing sessions directory behavior.

A complete spec without an ignored `.completed.json` routes to `complete`. After the configured final delivery succeeds, `complete` writes `.completed.json` in its shared spec directory; only then does it route to `syncspecs` and become eligible for archival. Cancelled specs remain eligible independently. Preserve the completion file when archiving; it remains uncommitted.

A spike may produce a new spec or bugfix but does not otherwise create a project commit. Spec record delivery belongs to `syncspecs`. Session cleanup must preserve associations for paused main-worktree specs. For shared and worktree-local `.gitignore` updates, lock the file itself, reread, update in place preserving existing rules and their order, and unlock.
