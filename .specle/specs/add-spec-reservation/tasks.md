# Tasks: Spec reservations

- [x] 1. Define the reservation record and identity contract.
  - [x] 1.1 Add meaningful guidance checks for the supported record, owner, participant and generated-identity contract.
  - [x] 1.2 Implement the reusable reservation policy and any required bundled record guidance; keep the CLI out of reservation management.
- [x] 2. Coordinate reservation acquisition and takeover.
  - [x] 2.1 Add guidance checks for acquisition, ownership conflicts and user-directed takeover with short-lock revalidation.
  - [x] 2.2 Update activation and relevant lifecycle guidance in installed and bundled skills.
- [x] 3. Handle delegation and isolated sessions.
  - [x] 3.1 Add guidance checks for delegated participation and separate session ownership.
  - [x] 3.2 Update delegation and session guidance to pass ownership context and retire participant entries when their work ends.
- [x] 4. Handle pause, resume and lifecycle exit.
  - [x] 4.1 Add guidance checks for retained paused reservations, explicit takeover, release on completion or cancellation, and read-only inspection.
  - [x] 4.2 Update pause, activation, completion, cancellation and other affected mutation boundaries in installed and bundled guidance.
- [x] 5. Validate distribution and behaviour.
  - [x] 5.1 Verify the supported workflows, generated ignore rules and unchanged short-lock semantics.
  - [x] 5.2 Run the project quality gates and reconcile the capability proposal.

- [x] 6. Preserve reservations across archive failure.
  - [x] 6.1 Add a guidance check for retaining ownership through archival and restoring it when needed.
  - [x] 6.2 Reconcile reservation, completion and cancellation guidance and their distributed copies.

- [x] 7. Replace brittle guidance wording checks.
  - [x] 7.1 Replace incidental prose assertions with meaningful distribution and ignore behaviour checks.
  - [x] 7.2 Verify the revised coverage and retain live-agent limitations in review evidence.

- [x] 8. Preserve existing Git ignore exceptions.
  - [x] 8.1 Test initialisation and update with existing user exceptions using Git ignore behaviour.
  - [x] 8.2 Adjust runtime ignore generation without narrowing the broad patterns or reordering user rules.
