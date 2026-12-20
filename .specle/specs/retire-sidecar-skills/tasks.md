# Tasks: Retire sidecar skills

- [x] 1. Capture the `define [<type>] <slug>` invocation and consolidate the bugfix definition contract in `define`.
  - [x] 1.1 Check the supported invocation, default change type, bugfix definition and test-first plan against the existing kind-specific safeguards.
  - [x] 1.2 Move the full bugfix definition and initial plan into installed and packaged `define`, preserving unselected `defined` state.
- [x] 2. Consolidate the refactor definition contract in `define`.
  - [x] 2.1 Check the supported refactor definition and incremental plan against its existing invariants and baseline requirements.
  - [x] 2.2 Move the full refactor definition and initial plan into both `define` copies without changing normal or spike definitions.
- [x] 3. Reconcile existing-sidecar preparation and activation.
  - [x] 3.1 Check named sidecar preparation, reuse and missing-prerequisite handling for both kinds.
  - [x] 3.2 Update `sidecar-preparation`, `activate` and `distil` guidance and frontmatter to use generic preparation without retired skill calls.
- [x] 4. Preserve Build, verification and relationship safeguards.
  - [x] 4.1 Check named bugfix and refactor Build and verification contracts, registry behavior and first-Build relationship boundaries.
  - [x] 4.2 Update the affected skills and policies while preserving selection, first activation, delivery and recovery semantics.
- [x] 5. Reconcile review and delivery routes.
  - [x] 5.1 Check accepted review follow-up routes and named sidecar delivery against existing records and authorisation boundaries.
  - [x] 5.2 Update `resolve`, `revise`, review, commit, complete and reporting guidance where needed to route via supported lifecycle owners.
- [x] 6. Retire managed skill inventory entries and maintain compatibility.
  - [x] 6.1 Check supported lifecycle routing, metadata scanning and generated skill-index contents using existing and fresh installations.
  - [x] 6.2 Update `ManagedSkill`, inventory, lifecycle handling and managed blueprint/index resources without changing durable `ChangeKind` values.
- [x] 7. Update existing deployments safely.
  - [x] 7.1 Check update and initialization with existing managed sidecar skills and unrelated project-owned guidance.
  - [x] 7.2 Reconcile retirement, ownership and rollback behavior using the existing distribution pipeline.
- [x] 8. Update entrypoints and documentation.
  - [x] 8.1 Audit installed and packaged skills, shared policies and workflows, index, CLI output and lifecycle documentation for supported guidance.
  - [x] 8.2 Update affected guidance and documentation while retaining meaningful references to sidecar kinds and release-time versioning.
- [x] 9. Verify compatibility and quality gates.
  - [x] 9.1 Exercise supported definition, activation, Build and verification behavior for both kinds, existing active and archived records, and normal-change and spike paths.
  - [x] 9.2 Run required project tests, Ruff, formatting, type checking, Vale and installed/blueprint Specle validation; compare results against requirements and design.
- [x] 10. Correct authorised review execution to define a new sidecar before activation, using `$define <type> <slug>`.
- [x] 11. Clarify the distinction between preparation and explicit joint-delivery linking for an already-built sidecar.
- [x] 12. Update release guidance to retain retired skill rows with *retired* version cells in the next skills changelog.

- [x] 13. Publish new definitions only after their required artifacts and status are complete, allowing a fresh retry after interruption.
- [x] 14. Use asynchronous filesystem reads in the new sidecar guidance tests.
- [x] 15. Remove negative assertions about retired skill paths while retaining the other update checks.

- [x] 16. Publish spike definitions and release creation locks before estimation.
- [x] 17. Consolidate existing spec naming and hidden-entry discovery into a managed workflow, and update collection scans.
- [x] 18. Verify supported inventory and reconciliation with hidden temporary entries.

- [x] 19. Invoke Estimate after both new and refined spike definitions, after releasing locks.

- [x] 20. Align verification criteria with instructional guidance and executable lifecycle boundaries.
- [x] 21. Use asynchronous filesystem operations in the new inventory test.
- [x] 22. Remove wording-sensitive assertions without useful contract coverage.

- [x] 23. Make the new inventory test source setup asynchronous, including helper filesystem operations.
