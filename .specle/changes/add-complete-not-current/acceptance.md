# Acceptance: complete a change without keeping it current

- [x] **Scenario**: First completion releases a worktree while a PR remains open
  - **Given**: A selected change has finished implementation and review and its PR awaits merge
  - **When**: The user completes the change
  - **Then**: The primary worktree returns to main or a linked worktree detaches at upstream main, the matching selection and session association are cleared, and delivery remains resumable

- [x] **Scenario**: Reuse a linked worktree
  - **Given**: A linked worktree has completed its local hand-off for an open PR
  - **When**: A new session reuses it for another change
  - **Then**: The old branch and PR remain intact, the new branch is checked out, and the registry identifies the new change and branch

- [x] **Scenario**: Close a linked worktree
  - **Given**: A session worktree can be disposed safely
  - **When**: The user closes it
  - **Then**: Any required hand-off is performed and the linked worktree is removed without losing work or removing the primary worktree

- [x] **Scenario**: Open PR work can be resumed
  - **Given**: A released change's open PR needs conflict resolution or further review work
  - **When**: The user activates the change
  - **Then**: Its state and saved work are restored, and follow-up uses a fresh delivery and separate PR

- [x] **Scenario**: Triage a completed change before final closure
  - **Given**: A completed change has no `.completed.json`
  - **When**: Follow-up is requested regardless of the original PR state
  - **Then**: Triage can proceed and resulting work uses a separate PR while retaining prior delivery evidence

- [x] **Scenario**: Follow-up depends on an open PR
  - **Given**: The original PR is open and follow-up uses a separate PR
  - **When**: The follow-up target is chosen and its PR merges
  - **Then**: The target reflects the case-specific dependency and an intermediate-branch merge is not recorded as final delivery to main

- [x] **Scenario**: A finally closed change cannot be activated
  - **Given**: A completed change has `.completed.json`
  - **When**: Activation is requested
  - **Then**: Activation stops because the change is finally closed

- [x] **Scenario**: Recover a paused completed change
  - **Given**: A completed change has paused saved work
  - **When**: It is activated for follow-up
  - **Then**: Pause recovery finishes before follow-up begins

- [x] **Scenario**: Follow up a separately delivered sidecar
  - **Given**: A completed sidecar has its own PR delivery and is not finally closed
  - **When**: Follow-up is requested
  - **Then**: It can use a fresh delivery without replacing an active primary selection

- [x] **Scenario**: Preserve unrelated active work during session cleanup
  - **Given**: The associated worktree has a different active change or sidecar
  - **When**: Session cleanup is requested
  - **Then**: Its checkout and association are preserved

- [x] **Scenario**: Named completion preserves other active work
  - **Given**: A change awaiting final delivery is not selected and another change or sidecar is active
  - **When**: The user completes the named change
  - **Then**: Completion proceeds without selecting it and preserves the other selections and work

- [x] **Scenario**: A merged PR updates the current checkout
  - **Given**: The named change's PR has merged
  - **When**: Its final completion runs on main or another branch
  - **Then**: It refreshes remote main and updates main or rebases the current branch as applicable, reporting conflicts without losing work

- [x] **Scenario**: Sync finalises eligible changes
  - **Given**: Completed changes await PR finalisation
  - **When**: Sync finds eligible merged deliveries
  - **Then**: It completes them and fetches and fast-forwards local main when merges occurred

- [x] **Scenario**: Sync handles an optional completion record
  - **Given**: Delivery has been confirmed for a completed change
  - **When**: Sync processes its completion records
  - **Then**: It delivers a record when one needs delivery and skips that step when none does

- [x] **Scenario**: Other delivery models complete once
  - **Given**: The project uses local-only, local-branch or shared direct delivery
  - **When**: The user completes a delivered change
  - **Then**: The existing delivery can be finalised in a single completion

- [x] **Scenario**: Resume a completed change’s triage hand-off
  - **Given**: Triage began while the change was `complete` and recorded its findings
  - **When**: Resolution resumes after interruption
  - **Then**: Resolve uses the recorded origin and scope to restore or continue the correct lifecycle state

- [x] **Scenario**: Route a completed change’s finding to a separate change
  - **Given**: Triage started from `complete` and the finding is routed to a separate change
  - **When**: Resolve reconciles the separate route
  - **Then**: The original change returns to `complete` with its delivery evidence intact
