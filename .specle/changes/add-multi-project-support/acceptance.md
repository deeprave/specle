# Acceptance scenarios

- [x] **Scenario**: Connect a project without a session
  - **Given**: A project connects to a shared control directory and has no session association
  - **When**: Its project membership is registered and projects are listed
  - **Then**: The project is discoverable independently of any session

- [x] **Scenario**: Reject a shared session for an unregistered project
  - **Given**: A project has no previous session registration in the control directory
  - **When**: A session is registered for that project
  - **Then**: The session is rejected and no project registration or session association is created

- [x] **Scenario**: Remove the final session
  - **Given**: A registered project has one session association
  - **When**: That association is removed
  - **Then**: The project remains registered and discoverable

- [x] **Scenario**: Reject an ambiguous project association
  - **Given**: A requested project registration conflicts with a different registered project
  - **When**: Registration or a project-scoped operation is attempted
  - **Then**: Specle reports the conflict without silently reassigning the project or changing unrelated records

- [x] **Scenario**: List the current project
  - **Given**: Two registered projects have changes in the same flat control directory
  - **When**: Either project invokes `list` without project arguments
  - **Then**: The matching change rows belong to the current project

- [x] **Scenario**: List named projects
  - **Given**: Multiple registered projects have changes
  - **When**: `list <project-name> [<project-name2> ...]` is requested
  - **Then**: The result includes matching rows for those projects and identifies the owner of each multi-project row

- [x] **Scenario**: List all projects
  - **Given**: A control directory contains changes for multiple registered projects
  - **When**: `list --all` is requested
  - **Then**: Matching changes from every registered project are shown with project identity

- [x] **Scenario**: Report an unknown project
  - **Given**: A requested project name is not registered
  - **When**: It is supplied to project-filtered listing
  - **Then**: Specle reports the unknown project without substituting another project

- [x] **Scenario**: Filter archives and structured output
  - **Given**: Registered projects have archived changes
  - **When**: An archive listing is requested in a supported output format with a project filter
  - **Then**: The output applies the filter consistently and identifies owners in multi-project results

- [x] **Scenario**: Reject a foreign lifecycle operation
  - **Given**: A change is owned by a different registered project
  - **When**: The current project attempts to activate or otherwise mutate that change
  - **Then**: Specle reports the ownership mismatch before changing the record, selectors, worktrees or delivery state

- [x] **Scenario**: Report unresolved shared ownership
  - **Given**: A shared control directory contains a change whose owner is missing, invalid or not registered
  - **When**: Project ownership is needed to list or operate on the change
  - **Then**: Specle reports the unresolved ownership without assigning it to the current project

- [x] **Scenario**: Define for another project
  - **Given**: Another project is registered and has no active session
  - **When**: The user explicitly asks `define` to create a change for that project and its required context is available
  - **Then**: The new definition belongs to that project and the caller's selection and sidecar registry remain unchanged

- [x] **Scenario**: Preserve globally unique change names
  - **Given**: A change name already exists in the active or archive collection for any project
  - **When**: A definition for any project requests the same change identity
  - **Then**: Specle reports the collision and preserves the existing record

- [x] **Scenario**: Preserve single-project compatibility
  - **Given**: A project-owned control directory has an older change record without a project field
  - **When**: That project lists or works with the record
  - **Then**: Existing single-project ownership behaviour is preserved without requiring a session

- [x] **Scenario**: Refuse a shared rename selected in another project
  - **Given**: Two registered projects share control and a Git worktree of either project selects the target as a current change or sidecar
  - **When**: Shared rename or reconciliation rename is requested from either project
  - **Then**: Specle discovers the worktree through its registered project, refuses the rename and leaves all worktree-local selectors unchanged

- [x] **Scenario**: Report an unavailable project during rename preflight
  - **Given**: A registered participating project cannot be inspected for worktrees
  - **When**: A shared rename is requested
  - **Then**: Specle reports that selection safety could not be established and leaves the change and selectors unchanged

- [x] **Scenario**: Validate session cleanup worktrees
  - **Given**: A session association refers to a worktree
  - **When**: Cleanup or closure removes the association
  - **Then**: The worktree is verified against the current Git repository and close removes the worktree with Git successfully before removing the association

- [x] **Scenario**: Rename with separate lock scopes
  - **Given**: A shared rename has participating projects and live references
  - **When**: It runs preflight, renames the target and updates references
  - **Then**: Discovery holds no locks, the target rename uses its needed collection lock, `specle rename` also locks the destination name, and later updates use only their own necessary locks separately
