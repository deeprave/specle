# Support a shared Specle control plane

## Problem and outcome

Specle needs to share authoritative records across worktrees or related projects while retaining worktree-local runtime state. An optional control-directory binding identifies where shared Specle data lives without requiring changes to project files outside `.specle/`.

## Control-directory binding

Use a Git-ignored `.specle/specle.dir` within each worktree. It contains the path to the control directory itself: an absolute path is recommended, and a relative path resolves from the current worktree root. The path is complete; do not append `.specle` to it. The control directory may have any name and may be reached through symlinks.

In the main Git worktree, use Git’s current worktree top-level directory to resolve its `.specle/specle.dir` or default `.specle/`, including when Git metadata lives elsewhere. An additional worktree with its own binding uses that binding. Without one, a conventional linked worktree inherits the main worktree’s resolved binding or default `.specle/`. When Git metadata is stored separately, set the linked worktree’s `.specle/specle.dir` manually. When Git is not initialised, use `.specle/` in the current project directory.

Resolve `specs/`, `archive/`, `capability/`, the session registry in `sessions/`, and shared `context.json` against the control directory. Use `specle lock --context` to lock, reread and update shared context as a coordinated operation, following the existing short-lock protocol and ordering. The current worktree owns `.specle/current-change`, `.specle/current-sidecars`, and other local runtime data; the same local ignore rules apply.

## Sessions, registry and reservations

Use a shared session registry in the control directory’s Git-ignored `sessions/` directory, with one `<spec>.json` record per registered spec and its worktree session. Enforce one registered worktree association per spec as well as one association per worktree. Commands that traverse multiple session records, including listing, registration and removal, acquire the shared `sessions/.lock` while traversing. Preserve session commands; do not migrate old combined registry records. Do not introduce a separate project registry. Keep session associations distinct from reservation ownership. The separate session-registry investigation can consider further contention and multi-project concerns. Activation registers the main session when a change or standalone sidecar is activated. Sidecars activated alongside a change use that session association rather than creating another record; each spec retains its own reservation. Retain the session association when the spec is paused, completed or cancelled; remove unneeded associations through `session clean`. For the main worktree, it removes only an unneeded association and leaves the checkout intact; for an additional worktree it removes a safely disposable checkout and its association.

Before opening a new session, the originating session checks the spec’s reservation under its short operation lock and handles an existing reservation according to the user-directed reservation policy. After the worktree binding is established, the new session uses its own identity and rechecks and acquires the reservation during activation; the originating session does not pass its ownership to the new session. When `session` creates a Git worktree for a spec, establish that worktree's `.specle/specle.dir` with the absolute path to the control directory, reserve the spec for the new session, and activate it there. Establish the binding before resolving shared records for reservation and activation. The original worktree's selector and local runtime state remain independent.

Reservations remain skill-managed using the session and delegated-agent information available to skills. The CLI resolves shared paths and supplies short operation locks; it does not own or populate reservation records. Linked delivery sets retain the requirement for one owning session across the parent and participating sidecars; commit and complete check their reservations before authoritative mutation. Retain the implemented reservation and session ownership model.

## Shared lifecycle and delivery

Lifecycle skills from activation through completion must resolve authoritative records against the control directory. Git operations for shared records, including `syncspecs`, use the repository containing that directory rather than assuming the current worktree contains the records; report when the required Git operation cannot proceed. For an out-of-worktree control directory, completion can follow the current full-completion default without pushing an additional spec commit. Archiving specs becomes the responsibility of `syncspecs`. For a separate control checkout, `syncspecs` follows the configured delivery model, including its starting-branch requirements. A branch-and-PR model uses the configured default branch, a delivery branch and a PR for control records when the model requires them.

## Terminal spec reporting

Unarchived `complete` and `cancelled` changes and sidecars remain visible in `specs` and `specle specs`. Complete records use `complete` until `.completed.json` exists, then `syncspecs`; cancelled records use `syncspecs`. Show known concurrent sidecars as dependency context on their change, using the local active sidecar registry for the selected change and recorded historical relationships, without changing stored dependencies; an authoritative pause record continues to take precedence.

## Boundaries

The control plane remains an ordinary writable checkout. Do not add branch restrictions beyond the configured delivery model, introduce a bare repository or Python workspace, or add cross-machine coordination. Control-record delivery follows the configured model, including branches and pull requests when required.

## Verification direction

Verify standalone and shared layouts, path resolution including symlinks and arbitrary directory names, local selectors, shared specs and context, new-session binding and activation, reservation ownership, and the shared session registry, including per-spec associations. Exercise relevant skills and CLI path resolution without introducing negative-existence regressions.

## Review follow-up corrections

An empty control-directory binding is equivalent to an absent binding. Route outstanding review follow-up to `resolve` before `commit`, including incomplete accepted dispatches without pending replies. Paused shared records and duplicate-location diagnostics must work when the control directory is outside the worktree.

## Recovery and delivery follow-up

Pause refs belong to the recorded worktree repository, including when spec records are held elsewhere. Completion readiness is recorded in ignored `.completed.json` only after final delivery; `syncspecs` uses its presence, while cancellation remains independent. Spikes do not otherwise produce project commits and `syncspecs` handles spec record delivery. Preserve paused session associations and coordinate ignore-file changes using the file itself as the lock. Explicit binding failures and Git metadata errors must not silently select another inventory.
