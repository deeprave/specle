# Add release and documentation spec kinds

Specle recognises `release` and `docs` in durable kind values but does not yet support them as full lifecycle workflows. Introduce release as selected work and docs as a sidecar, with appropriate expedited preparation, verification, review and delivery, while preserving existing kinds and lifecycle safeguards.

A `release` has a spec, minimal requirements and a task plan. It does not require a capability proposal. Project configuration describes version management, version locations, changelogs and the applicable delivery and release mechanics, including CI where relevant. Simple releases use that configuration. When a project-owned local release skill exists, the release spec references it as a potentially more comprehensive description of the release procedure and may hand off applicable activities to it after activation. A local release skill is optional. Triage and resolve remain available when findings occur.

A `docs` sidecar has requirements and may identify the documentation and focus to update, but it does not require a specific or detailed task plan. It preserves the selected change or release and uses the sidecar registry and first-Build relationship rules. Its work is driven by the user's requirements, prioritises readability, and follows suitable lifecycle sequencing, verification and delivery. Document validation may use project-configured tools; record common examples separately where useful. Audit and update existing `docs/` documents for current behavior and resolve significant existing drift. User review can include rendering Markdown to PDF. Findings may come from automated tools or manual review. An interrupted all-declined review handoff continues to verification without requiring a docs task plan.

## Boundaries

Respect configured delivery models, user authority, project-specific release and documentation practices, and existing ownership of archival by `syncspecs`. Do not assume a release provider, publish automatically, or require an optional local skill for simple release work. Avoid making this change depend on future analysis or other independent specs.

## Verification direction

Check both kinds across definition, activation, lifecycle routing, status, verification and delivery, including a configuration-only release, an optional local-skill release, and requirements-led documentation work. Preserve existing change, sidecar and spike behavior.

Selected primary work retains its own kind and receives shared selection safeguards. A missing protected ref reports the saved kind when validated evidence establishes it.

Docs Build records its completion before Verify so an interrupted handoff is resumable. A spike is exclusive of active sidecars in its worktree. Local release handoff reuses confirmed project-specific context.
