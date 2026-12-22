# Requirements: Add release and documentation spec kinds

## Requirement 1: Support release and docs kinds

1. Specle SHALL recognise `release` as a selected workflow kind and `docs` as a sidecar workflow kind in the durable schema, lifecycle metadata, validation, routing, status and relevant user-facing guidance.
2. Both kinds SHALL use applicable verification, review, triage, resolve, delivery and completion mechanisms while preserving their recorded kind and existing delivery identities.
3. Existing normal changes, bugfixes, refactors and spikes SHALL retain their established behavior, selection and relationship rules.

## Requirement 2: Expedite release preparation

1. A release SHALL have a spec, minimal requirements and tasks sufficient to describe and carry out the release.
2. A release SHALL NOT require a capability proposal. Other applicable checks and lifecycle evidence remain available.
3. Project configuration SHALL describe applicable version management, including locations and multiple version-bearing files, changelog updates and release delivery mechanics, including CI-triggered actions where relevant. Unknown project-specific procedures SHALL be established with the user rather than invented.
4. Configuration SHALL support simple release scenarios without requiring a local release skill. If a project-owned local release skill exists, a release spec SHALL reference it as a potentially more comprehensive description of release activities and MAY hand off applicable work to it after activation.
5. Release verification and review SHALL precede delivery; triage and resolve SHALL be available when findings occur, without imposing unnecessary work when there are none.

## Requirement 3: Support requirements-led documentation work

1. A docs sidecar SHALL capture the user's documentation requirements and any useful focus or affected documentation; it SHALL NOT require a specific or detailed task plan. It preserves the selected change or release, registers in current-sidecars, and follows established sidecar first-Build relationship, pause, verification and delivery rules.
2. The docs lifecycle SHALL support sequencing, implementation, verification, review and delivery appropriate to the work, prioritising readable documentation.
3. Documentation verification SHALL use applicable configured validation tools and support manual user review. Guidance SHALL identify Markdown-to-PDF rendering as an optional review aid.
4. Findings from automated validation or manual review SHALL follow applicable triage and resolution routes without requiring findings when there are none.

## Requirement 4: Honour project delivery and preserve evidence

1. Each kind SHALL follow the configured local or remote delivery model and retain durable delivery evidence through correction and completion.
2. Completion SHALL preserve user authority over external actions and leave terminal records for `syncspecs` to archive under the existing workflow.
3. Verification SHALL cover supported release and docs routes, the optional local release skill, configuration-only releases, documentation validation guidance and compatibility with existing kinds.

## Requirement 5: Reconcile repository documentation

Audit the existing `docs/` documentation against the current implementation and managed guidance. Update outdated lifecycle, layout, frontmatter and spec-record information as needed, including the release and docs kinds, while preserving accurate unrelated content.

A docs sidecar awaiting verification after an all-declined review SHALL report `verify` without requiring a task plan; work still in Build or failing verification SHALL continue to report `build`.

Selected primary work SHALL preserve its actual spec kind and apply selector, conflict and lifecycle safeguards without assuming it is kind change. Lost protected-ref reports SHALL show the kind only when validated saved evidence establishes it.

A docs sidecar SHALL record Build completion before handing off to verification, clear that evidence before further implementation or after verification failure, and resume an interrupted handoff at Verify. A spike and active sidecars SHALL be mutually exclusive within a worktree. Release handoff SHALL reuse established project-specific release context.
