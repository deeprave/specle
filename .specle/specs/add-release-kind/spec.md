# Add a release spec kind

Specle recognises `release` in its status schema but does not currently treat it as a workflow kind. Releases therefore use a normal change and manually carry the work described by the repository-local `release` skill. This leaves the release lifecycle and its delivery record dependent on conventions rather than the kind's own workflow.

Make `release` a first-class expedited spec kind. A release should remain selected work with durable lifecycle and delivery evidence, but it should skip ordinary discovery artefacts and implementation alignment that do not add value to a versioned release. A release kind has a direct dependency on a repository-local, non-Specle `release` skill: that skill is the authoritative source of project-specific release preparation and must enumerate those activities as the release record's task plan.

When a repository has no local release skill, release work must stop before a release record is defined or activated. The agent must elicit the project's release procedure one focused question at a time, create and validate a local release skill from those answers, then use that adopted skill for the release flow. Portable Specle must not invent or package a universal provider, publishing, tagging, or release procedure.

The expedited lifecycle is:

1. Create or resume a `release` record without `spec.md`, `requirements.md`, or `estimate.md`.
2. Enumerate the release tasks from the release skill and activate the release directly into its executable work.
3. Build the tasks without the normal implementation-alignment confirmation, then validate and review the completed release.
4. Route validation or review findings through triage, resolve, and revise so incomplete or incorrect release tasks are corrected, then revalidated and rereviewed.
5. Commit the approved release. Pull-request findings may use the same triage, resolve, revise, and corrective recommit loop.
6. Complete the delivery by archive-finalising on the existing pull request, pushing the archive update, requesting auto-merge, then synchronising local `main` after merge.

This change concerns the generic Specle lifecycle and managed skills, not a particular package version, publishing provider, tag, or release contents.

## Verification direction

Exercise definition, activation, task enumeration, build, verification, review, triage, resolve, revision, recommit, and completion routing for `release` records. Prove that skipped artefacts and the skipped build-alignment prompt apply only to releases, that release delivery evidence is recorded before archival, and that existing normal changes, sidecars, and spikes retain their current behaviour.
