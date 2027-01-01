# Isolated sessions

### Requirement: Start independently accessible change work

Specle can guide creation of a separate agent session and Git worktree for a named change when the host supports it.

#### Scenario: Start supported session

- **WHEN** a user requests a session for a change accessible in the shared control directory and a suitable host operation is available
- **THEN** Specle starts a separate user-accessible session on the intended branch and worktree while preserving the original session and checkout

#### Scenario: Keep ownership separate

- **WHEN** a session opens a separate session for work
- **THEN** the new session uses its own reservation identity rather than inheriting the opening session's ownership

#### Scenario: Host operation unavailable

- **WHEN** the active host does not expose the necessary operation to the agent
- **THEN** Specle reports the limitation and provides appropriate manual steps without claiming a session was created

#### Scenario: Change is unavailable in the shared control directory

- **WHEN** the named change is absent from the shared control directory
- **THEN** Specle reports that it is unavailable without silently copying or committing local work

#### Scenario: List available sessions

- **WHEN** a user requests `session list`
- **THEN** Specle shows sessions and associated details available from the active host, reporting unavailable information without inventing associations

#### Scenario: List sessions created in other clients

- **WHEN** sessions have been registered from different clients and worktrees
- **THEN** Specle lists their known associations from shared local metadata without claiming they are currently live

#### Scenario: Register sessions concurrently

- **WHEN** independent sessions update the shared registry concurrently
- **THEN** cross-process locking and atomic replacement preserve each completed update

#### Scenario: Inspect registered worktree usability

- **WHEN** a registered worktree is missing, no longer registered, or on a different branch
- **THEN** session listing reports that checkout state without claiming the client conversation has ended

#### Scenario: Reject unsafe cleanup

- **WHEN** a registered worktree is on a different branch or contains uncommitted, untracked or ignored work
- **THEN** Specle preserves the worktree and reports why cleanup cannot proceed

#### Scenario: Association changes during cleanup

- **WHEN** a worktree association is replaced or updated after cleanup inspects it
- **THEN** cleanup preserves the current association and reports the conflict

#### Scenario: Clean up a disposed worktree

- **WHEN** a user explicitly requests cleanup of a safely removable worktree whose branch is disposed of
- **THEN** Specle removes the worktree with Git and updates its registry association while preserving work, branches and conversations

#### Scenario: Share session records

- **WHEN** worktrees share a control directory
- **THEN** per-change session records and the registry lock are shared; a change and worktree have at most one association each

#### Scenario: Retain a paused session

- **WHEN** the main-worktree change is paused
- **THEN** session cleanup retains its association until it is no longer needed

### Requirement: Project-aware session associations

Session associations retain a stable Specle session identity across agent clients. Re-registering without an ID retains the current identity; an explicitly conflicting ID is rejected without changing the association. New records include the owning project; a project-owned record can imply its current project. The flat registry and shared lock remain.

Explicit session and host identities must not be blank. When a registration omits its project, Specle infers it from the associated worktree if available; shared legacy records are not silently assigned to the caller's project when ownership is unknown.

Shared conversion preserves local session associations, assigns their project and retains the local copy until verified connection. Active renames update identifiable session associations while retaining the stable session identity and refreshing its revision.

Source: `examine-session-registry`.

## Pending changes

### add-multi-project-support

A durable project registry stores project names independently of session associations and keeps checkout locations separate. Registry updates use cross-process locking and atomic replacement, reject conflicting checkout ownership, and do not implicitly combine different checkouts under one name. Registered project lookup can resolve linked Git worktrees independently of sessions. Shared session registration requires existing membership and never creates it; session removal retains project registration. Shared session registration rejects a caller from another project without holding multiple locks during registration.

Shared session removal validates the worktree against the current Git repository. Closing an associated worktree removes it using Git first and removes the association only after Git succeeds. Session removal compares resolved worktree paths and checks the recorded revision. Session association renames write a valid new association before removing the old one.
