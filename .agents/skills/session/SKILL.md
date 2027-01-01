---
specle_managed: true
specle_version: "1.0.0"
name: session
specle_group: Coordination
description: >-
  Start, list, clean and close independent change worktrees and sessions.
usage: >-
  Use session new <change-name>, session list, session clean <change-name>, or session close [<change-name-or-worktree>] to manage independent work and worktrees.
---

# Manage independent change sessions

Use the `control-directory` workflow before accessing Specle records.

Use `session new <change-name>` for a separate user-accessible session on its own branch, with a new or explicitly chosen reusable worktree. Use `session list` for known sessions, `session clean <change-name>` to finish the local hand-off and release an association without deleting the worktree, and `session close [<change-name-or-worktree>]` to perform any required hand-off and remove a safely disposable linked worktree. An omitted close target means the current worktree. Preserve unrelated sessions, selections and work. A subagent or worktree attached to the current session is not a separate user-accessible session.

Read `.agents/policies/{lifecycle,delivery}.md`, `.agents/project/delivery.md`, and `.agents/project/delivery.json`. Check the active host's available tools and project instructions; do not assume that another client exposes the current host's APIs. Obtain data using the host's available interfaces rather than guessing identifiers, paths or states.

A separate session has its own reservation identity. The originating session checks the target reservation before opening a new session. Do not pass the originating session’s reservation ownership to it; the new session rechecks and acquires the reservation under its own identity during activation.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Lock the named local active change while snapshotting its local definition and requirements. Session-registry operations use their own separate registry lock. Use the `operation-locks` workflow.

## Shared registry

The session registry is the ignored `sessions/` directory in the resolved control directory, with one `<change>.json` record per session. Use `specle paths` to find it. One change has at most one worktree association and one worktree has at most one association. `specle init` and `specle update` establish local ignore rules.

Use `specle session list` for the recorded associations. Use `specle session register --change <name> [--project <project>] --branch <branch> --worktree <absolute-path> [--session-id <id>] [--host-id <id>]` to register or refresh an association, and `specle session remove --worktree <absolute-path> --revision <revision>` only after the cleanup described below. The registry interface owns the cross-process lock and atomic read–modify–write; do not edit the registry directly. A record is an association, not proof of a live conversation. Supply the owning project when known; otherwise a project-owned control directory implies the current repository. New records include the project and records in a control plane shared across projects must specify it. Use the `reservation` workflow for the Specle session identity. Preserve and report any session or branch already created if registration fails.

## New session

1. Require an explicit valid change name and resolve its kind and state. Read the project delivery model, base branch and branch naming convention. Determine the exact intended branch from the change name and policy; do not replace the current selection or activate the target here.
2. Check the target reservation under its short operation lock and apply reservation policy before opening a new session. Establish the current configured base commit; for an upstream model refresh the configured remote target without switching the current checkout. The new session accesses the authoritative change through the shared control directory; do not copy, commit, stash or migrate local work silently.
3. Check the exact intended branch and existing worktrees. If the user chooses to reuse a worktree, first perform any needed `session clean` hand-off for its existing change, verify it is suitable and that no staged, unstaged, untracked or ignored work would be lost, and preserve its valid control-directory binding. Create or select the new change branch from the configured current base without checking out a branch owned by another worktree. After the old association has been released and the new branch is ready, register the new change, actual branch and worktree through the shared registry interface. Apply the target reservation rules, have the intended session activate the change, then return without creating another worktree. If cleanup, checkout or registration fails, report the actual branch and association and preserve recoverable work. Otherwise, if a branch or worktree already exists, report it and obtain the user's direction before reusing it or choosing an alternative. Do not reset, overwrite or force-delete anything. Check whether the current host can create a separate interactive session on the verified branch in its own worktree before making partial changes; if not, use the manual route below.
4. When the host can target an existing branch but cannot specify both a new branch and its base, create the intended branch at the verified base without checking it out. Request a separate host session on that branch in a new worktree. Pass the change name and direct the new session to wait until its control-directory binding is established, then activate the change with its own reservation identity; do not implement or deliver without the required workflow alignment. Report the returned client conversation identifier, branch, base and worktree when available; keep that identifier separate from the Specle session ID. A pending response is not a ready session; do not use a pending client identifier as a ready thread identifier.
5. Once the worktree is known, create its ignored `.specle/specle.dir` containing the absolute resolved control-directory path before its session activates. Have the new session acquire its own reservation and activate the change. Register the association using the shared registry interface and the Specle session identity established by the `reservation` workflow. If a ready host response omits the worktree path, inspect Git's worktree inventory for the exact verified branch and register only a uniquely established path; otherwise report that the association could not be recorded. If creation remains pending or fails, report the actual state and any branch or worktree already created; do not claim success or delete those resources. If the session is created but registration fails, report the actual session and failure for recovery.

## List sessions

Read the registry without modifying it and inspect `git worktree list --porcelain -z`. Where the active host exposes session enumeration, obtain its sessions and use the host's project context to identify sessions for this repository; follow pagination when available. Present the known change, Specle session ID, branch and worktree; identify any client conversation ID separately. Show title or live state only when the relevant host establishes it. If the host does not establish a session's project or association, do not claim that it belongs to this project. Check the registered checkout path exists as well as whether it appears in Git's inventory; report a missing path, unregistered worktree, or checkout no longer on its recorded branch as unavailable or mismatched. Do not infer that a conversation has ended merely from a worktree or registry entry. If a host cannot enumerate sessions or a field is unavailable, say so and identify its manual session view. Sessions created outside this skill need not be registered.

## Clean a session

Require an explicit change name and locate its registry association. If more than one association matches, ask the user to identify the intended worktree. Check the authoritative change and reservation; preserve a paused change's association. Inspect the associated worktree’s `current-change` and `current-sidecars` before any completion hand-off; if either identifies unrelated active work, preserve the checkout and association and stop. If this cleanup was invoked by `complete`, use the hand-off already performed and do not invoke `complete` again. Otherwise, if the change still needs its applicable completion hand-off, invoke `complete <change-name>` in the context of this cleanup and return to this procedure afterward. Completion invoked by cleanup must not invoke `session clean` recursively. An open PR can finish its local hand-off without waiting for merge; retain its branch and delivery identity. Preserve or report other active sidecars and unrelated work.

After the hand-off, reread the association and the target worktree’s `current-change` and `current-sidecars`. If either identifies unrelated active work, preserve that checkout and its association, report the blocking selection, and stop before detaching or removing the association. Clear only the matching selection at the completion boundary, and retain the association if that change is still locally active or cleanup is incomplete. For a reusable linked worktree, detach it at the current configured upstream main commit without checking out a branch owned by another worktree; use the `change-checkout` workflow to preserve affected records and capability files and stop if work cannot be retained. For a primary worktree, retain its configured main branch. Verify the inspected worktree is listed in the current Git repository before removing its association using `specle session remove --worktree <path> --revision <revision>`, except when invoked by `session close`: then return the inspected association to the caller and defer its removal until worktree removal succeeds. If the association changed, preserve it and report the conflict. Leave the worktree, its valid control-directory binding, delivery branch and PR in place. Report any work that prevents safe reuse; never discard it.

## Close a worktree

Resolve the named change or explicit worktree path, or use the current worktree when no target is given. Inspect its association and checkout. If it has an association, perform the applicable `session clean` hand-off first, deferring association removal; preserve the inspected worktree and revision evidence needed for closure. If a previous cleanup already removed the association, inspect the selected worktree directly and ensure neither `current-change` nor `current-sidecars` identifies active work before proceeding. Never remove the primary worktree or a locked checkout. Inspect Git and ignored files and do not remove a worktree with staged, unstaged, untracked or ignored work that would be lost; the session-created `.specle/specle.dir` binding is disposable only when it still points to the recorded shared control directory. If the host reports that a session still uses the checkout, coordinate its release before removal; missing host activity data is not evidence that a conversation ended. If the current host cannot safely release or remove its own checkout, report the remaining step for a different worktree or host instead of claiming success. When safely removable, use `git worktree remove <path>` without force from outside that checkout, then remove any inspected association by worktree and revision. If cleanup or removal fails, preserve any association and report the actual state and recoverable work. If the association changed after worktree removal, report the registry conflict. Never delete a branch, remote ref, conversation or unrelated registry entry.

## Host-specific hand-off

- **Codex desktop:** when its project and thread tools are available, use `list_projects` to identify the Git project and `create_thread` with a worktree environment targeting the verified branch. `create_thread` creates a separate user-visible task only for an explicit new-session request. It may return a pending client identifier or ready thread and host identifiers; preserve the distinction. Use `list_threads` for host-visible sessions when available, without inventing worktree or change associations not returned by the host.
- **Claude Code:** separate sessions can run in separate worktree directories. If no agent-callable session creation is available, explain how the user can create a worktree at the verified base and launch Claude in a separate terminal. See [Claude Code session guidance](https://code.claude.com/docs/en/how-claude-code-works).
- **Cursor:** when an agent-callable independent-session operation is unavailable, direct the user to its Agents Window and worktree workflow. See [Cursor worktrees](https://cursor.com/changelog/04-24-26).
- **Antigravity:** when no suitable agent-callable operation is available, direct the user to create a new conversation using new-worktree mode. See [Antigravity projects](https://antigravity.google/docs/projects?platform=mac).

For any host without an operation that fulfils the requested session, branch and worktree, explain the missing capability and give concrete manual steps. Do not create a partial branch or worktree solely as a fallback unless the user requests it, and do not claim a session exists until it does.

## Boundaries

- This skill does not stop, archive, delete or kill a client session, and does not delete branches or remote refs.
- Never copy worktree-local context, selectors, or uncommitted work to the new worktree.
- Never treat Git worktree presence as proof that a client session is alive.
