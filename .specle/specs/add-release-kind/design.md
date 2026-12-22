# Design: Release and documentation spec kinds

## Current state

`ChangeKind` already contains `docs` and `release`, but `WORKFLOW_KINDS`, managed lifecycle frontmatter, routes and kind-specific skill preflights do not provide complete workflows for either. Skills currently generally assume a normal selected change has a task plan and capability proposal. The project-owned release skill currently orchestrates a normal change and must not recurse when used as a release procedure.

## Kind and lifecycle integration

Treat release as selected change-like work and docs as a sidecar alongside bugfix and refactor. Extend the shared kind classification and managed lifecycle declarations and routes, preserving explicit sidecar and spike boundaries. Inspect each selection, pause, resume, reporting, validation, review, triage, resolve, commit and completion path for kind assumptions. Continue existing correction loops and delivery identity semantics; terminal archival stays with `syncspecs`.

## Release preparation and execution

A release record contains `spec.md`, minimal `requirements.md` and a practical `tasks.md`. It does not require `capabilities.md` or capability distillation for the release itself. Establish project release configuration through existing project guidance and onboarding conventions, covering version locations and updates, changelogs, delivery, release and CI mechanics without imposing a provider. If configuration is insufficient for a requested action, obtain the missing project-specific facts.

Discover an optional project-local release skill through project guidance. A release spec references it when present and may hand off applicable activities after activation; guard the integration against recursively invoking release creation. Simple configured releases remain valid without that skill. Do not infer permission to publish, tag or perform external actions from the presence of configuration or a skill.

## Documentation work

A docs sidecar carries requirements and may identify focus and files. It need not carry a detailed task plan; lifecycle readiness, Build and progress reporting must support this explicitly rather than fabricate tasks. Preserve first-Build alignment and applicable quality and review gates unless project policy says otherwise. Guidance prioritises readability, documents optional validation tooling and identifies Markdown-to-PDF rendering as one possible manual review aid.

## Repository documentation

Audit `docs/LAYOUT.md`, `docs/FRONTMATTER.md`, `docs/spec-records.md` and `docs/LIFECYCLE.md` against the current implementation and managed guidance. Correct existing drift as well as release and docs kind changes, preserving accurate material. In particular, reconcile shared-control-directory ownership and deferred `syncspecs` archival with the actual workflow.

## Validation strategy

Exercise supported routes and observable behavior for both kinds, including missing optional artifacts, project configuration, optional local release skill, existing selection and delivery models. Test correction, pause/resume and compatibility with existing kinds where affected. Guidance checks should assess meaningful contracts and not depend on incidental wording. Verify both packaged and installed managed guidance and the project-owned release skill where changed.

## Open implementation details

Determine the smallest compatible project-configuration representation during implementation planning; avoid adding a new CLI or external integration unless necessary. Existing delivery and release policy remain authoritative for external actions.

## Documentation review scope

For a docs spec, review its requirements and relevant target changes directly. A task plan is optional and is not the source of review scope when absent. Preserve the review boundary against unrelated work.

## Docs sidecar coordination

A docs sidecar remains unselected, registers in current-sidecars, and follows existing standalone and concurrent sidecar limits, first-Build relationship history, pause/resume, review and delivery. Its requirements replace the need for a detailed task plan; named Build and Verify must support it explicitly. Release remains selected work.

For an interrupted all-declined handoff, use the existing resolved review and passing prior verification evidence to identify the pending verification route. A failed verification or stale evidence must not trigger that route. Do not infer completion from a missing task plan.

Before corrective Build starts changing implementation, invalidate prior review and verification evidence under the spec lock. This ends any verification handoff; an interruption must leave Build as the next action.

Use the shared primary-kind classification for runtime decisions and generic selected-primary language for shared safeguards; retain kind-specific preparation rules. For a missing protected ref, derive reporting kind from validated status captured in the pause record rather than assuming a kind.

Record docs Build completion in the existing progress record before invoking Verify; clear it before subsequent implementation and when verification fails. Keep the all-declined route. Check worktree selector and sidecar registry before spike activation, sidecar activation, named Build and pause. A selected release hands off directly using its recorded project-specific context.
