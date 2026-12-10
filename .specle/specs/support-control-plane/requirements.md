# Requirements: Shared Specle control plane

## Requirement 1: Bind a worktree to a control plane

1. A worktree SHALL use an ignored root-level `.specle.root` file, containing one relative or absolute path to the authoritative control-plane `.specle/` directory.
2. The path SHALL resolve relative to the worktree root when it is not absolute and SHALL be validated before authoritative state is read or changed.
3. Without `.specle.root`, Specle SHALL retain the existing standalone layout and behaviour.
4. With `.specle.root`, authoritative specs, archives, capabilities, shared context, project registrations and reservations SHALL resolve through the control plane, while selectors, sidecars, reviews and other runtime state remain local to the worktree.
5. All Specle-managed skills and relevant CLI operations SHALL use the same location-resolution rules.

## Requirement 2: Register projects

1. The CLI SHALL provide a `registry` command group that shares registry support with `session`.
2. `registry add` SHALL require the control-plane directory and a project name, usually the current directory basename, register the current project in that control plane, create its `.specle.root` binding and add only that file to the current project's `.gitignore`.
3. `registry rm` SHALL unregister the current project, remove its `.specle.root` binding and remove only the corresponding ignore rule.
4. The CLI SHALL assign unique dash-less UUID project and owner identifiers at registration. The binding and control-plane registry SHALL retain those identifiers with the project name and control-plane location.
5. The control plane SHALL NOT require a Git URL or registered worktree path.
6. A non-root worktree of a registered project SHALL use its own binding and local runtime files while using the same authoritative control plane.
7. `session new` SHALL register its new worktree as another instance of the existing project, retaining the project name and project identifier while assigning a distinct owner identifier before the session starts work.

## Requirement 3: Reserve active specs

1. Starting a spec SHALL acquire an exclusive, non-expiring reservation through the CLI before the activation workflow changes authoritative lifecycle state.
2. The CLI SHALL provide reservation lock, unlock, list, check and validation operations. It SHALL report the owner of an existing reservation and refuse an acquisition by another owner.
3. Each sidecar SHALL be reserved as its own spec. A linked delivery set SHALL have one owner across its primary spec and all linked sidecars.
4. Commit and complete SHALL verify that their owner still holds every participating reservation before their first control-plane mutation.
5. The control plane SHALL provide an explicit user-directed force-unlock operation for one or more specs. It SHALL not expire or reclaim reservations automatically.

## Requirement 4: Preserve control-plane scope

1. The control plane SHALL remain an ordinary writable checkout and this change SHALL NOT enforce its checked-out branch.
2. This change SHALL NOT introduce a bare repository, a Python workspace, or cross-machine coordination.
3. Control-plane project configuration SHALL not use branch or pull-request handling for its records.

## Verification direction

Exercise standalone and bound worktrees, relative and absolute bindings, project registration and deregistration, local-runtime and authoritative-path separation, non-root worktrees, reservation ownership and forced breaks, linked sidecar ownership, and commit/complete ownership checks. Verify relevant managed skills and CLI operations resolve the correct path.
