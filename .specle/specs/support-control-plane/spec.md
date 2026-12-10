# Support a shared Specle control plane

## Problem and outcome

Specle currently derives authoritative specs, archives, capabilities, context and local worktree state from one `.specle/` directory. A project with independent worktrees, or a related group of projects, needs those authoritative records in one separately managed control-plane checkout while each worktree retains its own ignored runtime state.

Support an ignored `.specle.root` file at a worktree root. Its one path value may be relative to that worktree root or absolute and identifies the control plane's `.specle/` directory. A worktree with no `.specle.root` retains the current standalone behaviour.

The control plane owns authoritative `specs/`, `archive/`, `capability/`, shared context, project registration and spec reservations. A worktree owns local `current-change`, `current-sidecars`, reviews and other ignored runtime JSON. Every Specle-managed skill must resolve the appropriate location before reading or changing either kind of state.

## Registry and reservations

Refactor the shared session-registry support into a peer project registry and expose it through a `specle registry` CLI group that shares the underlying implementation with `session`.

- `registry add` takes the control-plane directory and a project name from context, usually the current directory basename. It registers the current project with the control plane, creates `.specle.root`, and adds that ignored file to the project `.gitignore`.
- `registry rm` unregisters the current project, removes `.specle.root`, and removes only the corresponding ignore entry.
- The CLI assigns dash-less UUID identifiers for the project and its owner. `.specle.root` and the registry store the control-plane binding, project name, project identifier and owner identifier. The registry does not need to retain a Git URL or worktree path. Separate non-root worktrees use their own binding and local runtime files while resolving authoritative records through the same control plane.
- `session new` follows the same registration protocol for its new worktree: it retains the existing project name and project identifier, creates a distinct owner identifier, and writes the resulting binding before the new session begins work.

Starting any spec reserves it for one owner. A normal change and each sidecar are independently owned specs, but a linked delivery set must have the same owner. Activation must refuse a spec already reserved by another owner. Commit and complete must confirm continuing ownership of the primary spec and every linked sidecar before their first control-plane mutation.

The CLI owns reservation mutation and reporting: lock, unlock, list, check, validate and explicit force-unlock. The control plane may force-unlock one or more specs at the user's direction. Reservations do not expire automatically; an owner releases them or an authorised user explicitly breaks them.

## Boundaries

The control plane remains an ordinary writable checkout. This change does not enforce its checked-out Git branch, introduce a bare repository, create a multi-project Python workspace, or add cross-machine coordination. Its configuration must not use branch or pull-request handling for control-plane records.

## Verification direction

Verify standalone compatibility; absolute and relative bindings; ancestor and externally located control planes; registration and deregistration including exact ignore-rule preservation; local selectors versus shared authoritative records; non-root worktrees; reservation acquisition, ownership mismatch, release, forced break, validation and listing; and ownership checks for linked sidecars before commit and complete. Exercise all managed skills or shared path interfaces that resolve Specle records.
