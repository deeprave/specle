---
specle_managed: true
specle_version: "1.0.0"
name: session
specle_group: Coordination
description: >-
  Start, list, and clean up independent change worktrees and sessions.
usage: >-
  Use session new <change-name>, session list, or session clean <change-name> for independent work without displacing the current session.
---

# Manage independent change sessions

Use the `control-directory` workflow before accessing Specle records.

Use `session new <change-name>` for a separate user-accessible session on its own branch and worktree, `session list` for known sessions, and `session clean <change-name>` to remove a disposed, safely removable worktree. The current session, checkout, selector, and existing staged, unstaged and untracked work remain untouched. A subagent or worktree attached to the current session is not a separate user-accessible session.

Read `.agents/policies/{lifecycle,delivery}.md`, `.agents/project/delivery.md`, and `.agents/project/delivery.json`. Check the active host's available tools and project instructions; do not assume that another client exposes the current host's APIs. Obtain data using the host's available interfaces rather than guessing identifiers, paths or states.

A separate session has its own reservation identity. The originating session checks the target reservation before opening a new session. Do not pass the originating session’s reservation ownership to it; the new session rechecks and acquires the reservation under its own identity during activation.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Lock the named local active change while snapshotting its local definition and requirements. Session-registry operations use their own separate registry lock. Use the `operation-locks` workflow.

## Shared registry

The session registry is the ignored `sessions/` directory in the resolved control directory, with one `<change>.json` record per session. Use `specle paths` to find it. One change has at most one worktree association and one worktree has at most one association. `specle init` and `specle update` establish local ignore rules.

Use `specle session list` for the recorded associations. Use `specle session register --change <name> --branch <branch> --worktree <absolute-path> --client <client> --state <pending|ready> [--session-id <id>] [--host-id <id>]` to register or refresh an association, and `specle session remove --worktree <absolute-path> --revision <revision>` only after the cleanup described below. The registry interface owns the cross-process lock and atomic read–modify–write; do not edit the registry directly. A record is an association, not proof of a live conversation. Preserve and report any session or branch already created if registration fails.

## New session

1. Require an explicit valid change name and resolve its kind and state. Read the project delivery model, base branch and branch naming convention. Determine the exact intended branch from the change name and policy; do not replace the current selection or activate the target here.
2. Check the target reservation under its short operation lock and apply reservation policy before opening a new session. Establish the current configured base commit; for an upstream model refresh the configured remote target without switching the current checkout. The new session accesses the authoritative change through the shared control directory; do not copy, commit, stash or migrate local work silently.
3. Check the exact intended branch and existing worktrees. If a branch or worktree already exists, report it and obtain the user's direction before reusing it or choosing an alternative. Do not reset, overwrite or force-delete anything. Check whether the current host can create a separate interactive session on the verified branch in its own worktree before making partial changes; if not, use the manual route below.
4. When the host can target an existing branch but cannot specify both a new branch and its base, create the intended branch at the verified base without checking it out. Request a separate host session on that branch in a new worktree. Pass the change name and direct the new session to wait until its control-directory binding is established, then activate the change with its own reservation identity; do not implement or deliver without the required workflow alignment. Report the returned session identity, branch, base and worktree when available. A pending response is not a ready session; do not use a pending client identifier as a ready thread identifier.
5. Once the worktree is known, create its ignored `.specle/specle.dir` containing the absolute resolved control-directory path before its session activates. Have the new session acquire its own reservation and activate the change. Register the association using the shared registry interface, preserving host-provided session and host identifiers when available. If a ready host response omits the worktree path, inspect Git's worktree inventory for the exact verified branch and register only a uniquely established path; otherwise report that the association could not be recorded. If creation remains pending or fails, report the actual state and any branch or worktree already created; do not claim success or delete those resources. If the session is created but registration fails, report the actual session and failure for recovery.

## List sessions

Read the registry without modifying it and inspect `git worktree list --porcelain -z`. Where the active host exposes session enumeration, obtain its sessions and use the host's project context to identify sessions for this repository; follow pagination when available. Present known change, client, session identity, branch and worktree; label recorded `pending` or `ready` as creation state, not current activity. Show title or live state only when the relevant host establishes it. If the host does not establish a session's project or association, do not claim that it belongs to this project. Check the registered checkout path exists as well as whether it appears in Git's inventory; report a missing path, unregistered worktree, or checkout no longer on its recorded branch as unavailable or mismatched. Do not infer that a conversation has ended merely from a worktree or registry entry. If a host cannot enumerate sessions or a field is unavailable, say so and identify its manual session view. Sessions created outside this skill need not be registered.

## Clean a worktree

Require an explicit change name and locate its registry association. If more than one association matches, ask the user to identify the intended worktree. For a main-worktree association, first check the authoritative change for `.paused.json` and retain its association if paused. Then check the worktree-local `current-change` and `current-sidecars`: if the change is still locally active, report it and stop. Otherwise remove only the inspected association using its worktree and revision, leave the main worktree and all its files and branches in place, and return. Inspect Git's worktree list and the configured delivery target. For an existing registered checkout, compare its actual checked-out branch with the recorded branch; if they differ or the checkout is detached, report the mismatch and stop. Treat a branch as disposed only when the branch no longer exists or its work has been merged into the configured delivery target; report an unmerged branch and stop. Never remove the current or main worktree, a locked worktree, or a checkout with staged, unstaged, untracked or ignored work that would be lost. The session-created `.specle/specle.dir` binding is disposable when it still points to the recorded shared control directory; preserve any other ignored user work. Inspect the worktree with Git before removal and require it to be clean. If the host reports that a session still uses the checkout, ask the user to address it first; missing host activity data is not evidence that a conversation ended.

Before removal, retain the revision from the inspected registry association. For a safely removable checkout, use `git worktree remove <path>` without force. Only after successful removal, remove the association with `specle session remove --worktree <path> --revision <inspected-revision>`. If the association changed in the meantime, preserve it and report the conflict. If the checkout is already missing or unregistered, report the stale association and remove only the inspected revision when the user explicitly requests cleanup. If the association has no revision, report that it must be refreshed before removal. If Git removal or registry update fails, report the actual state and leave remaining work recoverable. Never delete a branch, remote ref, conversation or unrelated registry entry.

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
