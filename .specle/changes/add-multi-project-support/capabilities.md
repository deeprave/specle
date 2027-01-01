# Proposed capability changes

## Updated: Isolated sessions

Maintain project registrations independently of session associations. The project name is the stable key; checkout locations are separate discovery information. Shared session registration requires existing project membership and never creates it. Session removal preserves the project registration.

### Scenario: Register without a session

- **WHEN** a project connects to shared control without an active session
- **THEN** it remains discoverable as a participating project independently of session records

### Scenario: Reject an unregistered shared project

- **WHEN** a shared session is requested for a project without prior membership
- **THEN** session registration is rejected without creating membership or an association

## Updated: Inventory

Preserve the existing flat active and archive collections and globally unique change names. Default listing to the current project, allow named registered projects or all projects, and apply the same ownership filtering to active and archived results and all supported output formats. Multi-project rows identify their project; cross-project dependencies remain relationship context. Unknown project names and unresolved shared ownership produce diagnostics rather than inferred ownership.

### Scenario: List selected projects

- **WHEN** the user lists the current project, named projects, or all registered projects
- **THEN** matching changes are filtered consistently and multi-project results identify each owner, including in machine-readable output

### Scenario: Refuse a selected shared rename

- **WHEN** a shared rename or reconciliation rename targets a change selected by any worktree of a registered participating project
- **THEN** Specle refuses the rename and does not modify worktree-local selectors

### Scenario: Incomplete worktree discovery

- **WHEN** a registered project or worktree cannot be inspected during shared rename preflight
- **THEN** Specle reports that selection safety cannot be established and leaves records and selectors unchanged

## Updated: Managed installation

Shared connection registers a participating project only at the final verified connection boundary. Project keys are names and checkout locations are separately maintained; conflicting associations are reported rather than merged. Partial connection or registration preserves recoverable state for a safe retry. Existing single-project records retain their supported compatibility and shared unknown ownership is never assigned to the caller.

## Updated: Change lifecycle and planning

Project-aware ownership checks precede change-mutating operations and protect worktree-local selectors and active sidecars. Foreign or unresolved ownership stops mutation with a diagnostic. Explicit definition for another registered project uses its required available guidance, creates unselected work owned by that project, and leaves both the caller's selection and the target checkout unchanged.

### Scenario: Reject foreign work

- **WHEN** a project attempts a lifecycle mutation on a different project's change
- **THEN** Specle reports the mismatch before changing records, selectors, worktrees or delivery

### Scenario: Define for another project

- **WHEN** the user explicitly defines work for a registered project with available required guidance
- **THEN** the new change belongs to that project without requiring an active session or selecting the change

Source: `add-multi-project-support/requirements.md`, `acceptance.md` and `design.md`.

### Accepted review corrections

- **WHEN** a shared session registration is requested from a different project than the session and change owner, **THEN** Specle refuses it before changing shared registrations or associations.
- **WHEN** any discovered shared-worktree selector exists but cannot be inspected, **THEN** ordinary and reconciliation rename refuse before mutating the change. All registered worktrees remain in scope.

### Accepted coordination corrections

Shared rename discovers worktrees and selectors without locks, accepts preflight races, and uses only the necessary separate lock for the target rename and each subsequent update. Session cleanup validates worktrees against the current Git repository; close removes the worktree with Git before its association. `specle projects` lists registered projects and their checkout locations. No additional project-management commands or session-close option are provided.

Destination change-name claims are coordinated across active and archive operations; rename updates each affected change under its own operation lock. Git checkout discovery errors are reported rather than guessed. Session removal compares resolved worktree paths and retains revision validation. Session-association rename writes a valid new association before removing the old one, avoiding a filename/content mismatch if interrupted.
