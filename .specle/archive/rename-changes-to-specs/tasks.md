# Tasks

- [x] 1. Update active-store paths and lifecycle/status readers and writers for `.specle/specs/` in `src/specle/`, preserving selector, registry and archive behaviour.
- [x] 2. Rename the CLI listing command to `specle specs` and align its user-facing output in `src/specle/main.py`.
- [x] 3. Rename the managed `changes` skill to `specs`, updating skill enum, installation/update inventory and references in installed and blueprint resources.
- [x] 4. Audit and update user-facing documentation, skills, blueprints, policies, steering and project guidance to distinguish specs and their kinds.
- [x] 5. Move this checkout’s active store from `.specle/changes/` to `.specle/specs/`, preserving the selected spec and all other records.
- [x] 6. Update the PR validation classifier to recognise `.specle/specs/` metadata.
- [x] 7. Remove the obsolete `prepare` skill and reconcile inventory and lifecycle references.
- [x] 8. Extend `define` to create unselected bugfix and refactor specs at `defined`, and route sidecar creation through it.
- [x] 9. Audit documentation and skills for references to the removed prepare workflow and correct the lifecycle chart.
- [x] 10. Remove tests and assertions whose purpose is to check removed or renamed items no longer exist.
