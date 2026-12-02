# Requirements: Refactor Specle update

## Problem

Specle currently identifies installed generations and plans updates using a maintained release manifest and checksums of managed skill resources. This couples update to exact blueprint copies and fingerprinting, making it unsuitable for later template-generated installations.

## Intended outcome

Replace manifest and skill-fingerprint-based update decisions with per-blueprint `specle_version` metadata. Managed skills with a missing or older installed version are replaced as managed content; matching versions need no update. Preserve existing treatment of unmanaged content.

## Scope and boundaries

- Remove update code that consumes or identifies manifest generations, and remove skill fingerprinting and hashing support used for managed skill update decisions. Do not remove unrelated hashing that serves a different purpose.
- Add `specle_version` to managed blueprint documents, using the project version from `pyproject.toml` as the initial value. A blueprint's version changes only when that document changes; it is not automatically advanced merely because another document or the project version changes.
- On upgrade, replace a managed skill whose installed `specle_version` is missing or older than the blueprint version without a checksum or drift-based confirmation. A matching version does not require replacement, even if a user has edited the installed content.
- Retain the current handling of unmanaged skills and name collisions. Do not infer that unmarked user content is managed.
- Maintain the ability to install and update managed content, including existing resources, with the established dry-run and user-facing update workflow where applicable.
- This definition does not implement Chevron templates, template variables, generated-content baselines or content-drift detection. Those remain separate future decisions.
- Do not introduce an API or schema version bump without the user's explicit authorisation.

## Acceptance criteria

1. WHEN a managed blueprint is first versioned THEN its `specle_version` SHALL equal the version declared in `pyproject.toml` for that versioning change.
2. WHEN an individual blueprint document changes THEN its `specle_version` SHALL be updated to the applicable project version; unchanged documents SHALL retain their existing versions.
3. WHEN an installed managed skill and its blueprint have the same `specle_version` THEN an ordinary update SHALL NOT require replacement of that skill.
4. WHEN an installed managed skill has no `specle_version` or its version is older than the blueprint version THEN update SHALL replace it without confirmation or checksum, fingerprint or drift-based decisions.
5. WHEN an installed skill is unmanaged THEN its existing collision and update handling SHALL be preserved.
6. THE update workflow SHALL no longer depend on manifest generations or on hashes and fingerprints of managed skill content.
7. THE implementation SHALL maintain the existing update workflow's handling of managed resources and unmanaged content, except where explicitly changed above.

## Open detail

Managed policies follow the same version-based update and retirement rules as managed skills, with unmanaged collisions requiring confirmation. Each versioned blueprint document owns its version; decide how to represent future supporting resources without frontmatter when such resources are introduced.

## Verification direction

Exercise update outcomes for matching and differing versions, edited managed skills, unmanaged collisions and managed resources. Verify the version metadata contract and the ordinary dry-run and update behaviour with outcome-focused tests.

The separate `change-manifest-scope` work removes the maintained blueprint manifest file and its CLI command. This change removes the remaining update-side manifest and fingerprinting code.

## Audited integration points

- Replace manifest-generation detection, update planning and user-facing update-plan reporting together; remove exact/likely/indeterminate checksum-match claims and express outcomes in terms of per-blueprint versions. Preserve `--dry-run`, explicit unmanaged-collision handling and applicable `--yes`/`--force` behaviour.
- Update the managed inventory models, metadata parsers, frontmatter contracts, generated index and validation consumers affected by removing skill checksums. Preserve lifecycle and metadata validation. Replace checksum-based installed-content drift reporting with a version-based comparison of all managed blueprints and the project inventory. A missing `specle_version` in skill frontmatter always counts as drift. Do not treat matching versions as proof that installed content is unchanged.
- Audit the local-only release skill so release preparation updates `specle_version` only for changed blueprint documents using the user-authorised project release version; unchanged blueprints retain their versions. Do not bump the project, API or schema version without explicit user authority.
- Reconcile the managed policy inventory and supporting files within skill directories: identify ownership, apply the agreed per-document version model, and preserve unmanaged resources and collision handling. Apply the same update rules to managed policies; future resources without frontmatter need a representation when introduced.
- Update the README's update/conflict description and the manifest documentation to reflect the implemented workflow; reconcile any remaining documentation that describes the former manifest workflow.
- Refactor manifest-dependent inventory, installation, validation, update and release-workflow tests into meaningful behaviour coverage. Do not introduce or retain tests whose purpose is to assert that removed or renamed code or files no longer exist.
- The generic repository-manifest reference in onboarding and review-source fingerprints in triage/review are unrelated to Specle skill fingerprinting and remain outside this change.

A matching `specle_version` records the claimed blueprint version, not proof that installed content matches. Validation reports version drift, not content drift.

## Version-based verification

1. THE existing `specle validate` inventory comparison SHALL scan managed blueprint versions and the installed project inventory, comparing corresponding `specle_version` values to identify content needing update.
2. WHEN a managed skill's frontmatter lacks `specle_version`, THE comparison SHALL report it as version drift rather than treating it as current.
3. THE comparison SHALL identify missing or unexpected managed entries and version differences without fingerprinting or hashing skill contents.
4. THE `verify` skill and its applicable guidance SHALL use the version-based verification path for installed managed blueprints without duplicating the inventory comparison.
5. Version equality SHALL NOT be presented as proof that a user has not edited the installed content.

WHEN a managed skill is retired and no longer provided by the blueprint, update SHALL remove it without confirmation. Unmanaged skill collisions SHALL require confirmation before replacement.

## Release version ownership

1. Each versioned blueprint document owns its own `specle_version`; initially assign the current project version from `pyproject.toml`.
2. Immediately before release, after the project version is explicitly updated, compare each versioned document with its version at the previous release tag `v<version>`. If no previous release exists or the document has changed since that release, set its version to the current project version. Otherwise retain its existing version.
3. Changes within an unreleased project version do not require a separate revision identifier. A version indicates the release in which the document last changed, not proof that content is unchanged.
4. The release workflow SHALL respect the user's existing authority over project and schema version changes; this specification does not authorize any version bump.

WHEN a managed policy has a missing or older version, update SHALL replace it without confirmation; matching versions SHALL require no replacement and retired managed policies SHALL be removed without confirmation. Unmanaged policy collisions SHALL require confirmation.

WHEN an installed managed document has a newer version than its blueprint, THE update SHALL report a preflight conflict and apply no actions unless `--force` explicitly authorises replacing it with the older blueprint. `--yes` alone SHALL NOT authorise that downgrade.

WHEN a managed policy version is malformed, THE updater and validation SHALL treat it as missing and follow the unversioned policy path.

THE packaged blueprint validation and update preflight SHALL require a present, valid `specle_version` for every managed skill and policy blueprint, reporting invalid or absent blueprint versions before applying updates. A missing or malformed installed managed policy version SHALL remain unversioned.

WHEN a policy version uses unmatched or unclosed quotes, THE version SHALL be invalid: packaged blueprints fail validation and update preflight, while installed managed policies follow the unversioned path.

THE ownership marker for both managed skills and policies SHALL be `specle_managed: true`. `specle_group` remains skill grouping metadata, not an ownership marker. Preserve the distinction between managed and unmanaged content across installation, update, validation and retirement.

THE update SHALL not reject an installation solely because its generated skill index is stale. It SHALL validate actual skill metadata and lifecycle, and regenerate the index after applying an approved update. `specle validate` may continue to report a stale index. A declined conflict and a dry run SHALL not modify the index.

THE update SHALL validate skill dependencies and lifecycle against the complete projected post-update managed inventory after discovering installed and blueprint skills and planning all actions, before applying changes. Unmanaged collisions remain subject to user confirmation.

WHEN `--force` selects full managed replacement, THE update SHALL validate the inventory that force actually installs, rather than the selective ordinary-update projection, before writing.

WHEN `specle update --force --dry-run` is requested, THE output SHALL identify the managed skill and policy replacements and retirements the forced operation would perform, including matching-version documents, without writing.
