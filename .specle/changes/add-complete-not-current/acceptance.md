# Acceptance: complete a change without keeping it current

- [ ] **Scenario**: First completion releases a worktree while a PR remains open
  - **Given**: A selected change has finished implementation and review and its PR awaits merge
  - **When**: The user completes the change
  - **Then**: The worktree returns to main, the matching selection is cleared, and delivery remains resumable

- [ ] **Scenario**: Open PR work can be resumed
  - **Given**: A released change's open PR needs conflict resolution or further review work
  - **When**: The user activates the change
  - **Then**: Its existing state and branch are restored and the existing PR can be updated with an appropriate push

- [ ] **Scenario**: Named completion preserves other active work
  - **Given**: A change awaiting final delivery is not selected and another change or sidecar is active
  - **When**: The user completes the named change
  - **Then**: Completion proceeds without selecting it and preserves the other selections and work

- [ ] **Scenario**: A merged PR updates the current checkout
  - **Given**: The named change's PR has merged
  - **When**: Its final completion runs on main or another branch
  - **Then**: It refreshes remote main and updates main or rebases the current branch as applicable, reporting conflicts without losing work

- [ ] **Scenario**: Sync finalises eligible changes
  - **Given**: Completed changes await PR finalisation
  - **When**: Sync finds eligible merged deliveries
  - **Then**: It completes them and fetches and fast-forwards local main when merges occurred

- [ ] **Scenario**: Sync handles an optional completion record
  - **Given**: Delivery has been confirmed for a completed change
  - **When**: Sync processes its completion records
  - **Then**: It delivers a record when one needs delivery and skips that step when none does

- [ ] **Scenario**: Other delivery models complete once
  - **Given**: The project uses local-only, local-branch or shared direct delivery
  - **When**: The user completes a delivered change
  - **Then**: The existing delivery can be finalised in a single completion
