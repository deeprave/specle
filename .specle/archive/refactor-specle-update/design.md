# Design: Versioned blueprint updates

## Overview

Replace release-manifest and managed-content fingerprint decisions with an independent `specle_version` in each managed skill and policy document. Seed the blueprint versions from the existing project version without changing the project, API or schema version. A version describes the release in which a document last changed; it is not evidence that installed content is untouched.

## Architecture

Inventory scanning uses `specle_managed: true` as the shared ownership marker and parses identity and version from each managed skill and policy. `specle_group` remains grouping metadata and is not an ownership marker. The same inventory feeds update planning and validation. Update compares installed versions to the corresponding blueprints; validation reports missing, unexpected, unversioned and version-different managed entries as version drift. The verify skill invokes the existing validation path rather than reproducing comparison logic. Validate actual skill metadata and lifecycle but do not reject update because its generated index is stale. Regenerate the index after approved update actions; leave it untouched on dry runs or declined conflicts. `specle validate` retains its index diagnostics.

For managed skills and policies, update adds missing entries, replaces entries with missing or older installed versions, and removes retired managed entries without confirmation. Matching versions need no replacement. An installed version newer than the blueprint is a preflight conflict: report it and apply no actions unless `--force` explicitly authorises replacing it with the older blueprint. `--yes` alone does not authorise this downgrade. A collision with an unmanaged skill or policy requires confirmation. A directory without SKILL.md is not a skill, consistent with the recorded decision. Preserve dry-run, all-or-nothing preflight and explicit conflict override semantics.

Remove update-specific manifest generation detection, fingerprint models and hashing, retaining unrelated review-source fingerprints and repository manifest concepts. Existing blueprints contain SKILL.md documents and policy Markdown files; future supporting resources without versionable frontmatter need a separately designed representation rather than an invented format in this change.

## Version and release

Store `specle_version` in each managed document's frontmatter, parse it as a comparable project version, and initialize it from `[project].version`. Packaged managed skill and policy documents must have a present, valid version; reject missing or invalid blueprint versions during blueprint validation and update preflight before any writes. Installed documents missing a version require an update and produce version drift. Treat a malformed installed managed policy version as missing, so update and validation use the unversioned policy path. Parse the full version scalar and reject mismatched or unclosed quotes: malformed packaged values fail preflight, while malformed installed values remain unversioned.

Immediately after the release skill updates the user-authorised project version, it identifies the previous release tag `v<version>` and compares each versioned document with that tag. Set the current project version on changed or newly added documents; retain unchanged documents' prior versions. If no previous release exists, set all versioned documents to the current version. The release skill must show the resulting files before its existing commit authorisation and must not autonomously change any project, API or schema version. Document that changes between releases share the next release version; no separate revision is introduced.

## Output and errors

Update output identifies additions, upgrades, retirements and unmanaged collisions without inventing a detected release generation or claiming content drift. Validation reports version mismatches and missing versions, distinguishing them from proof of a local modification. Surface unreadable or invalid metadata and Git/tag errors using established failure handling; do not treat an inaccessible prior release tag as proof that no previous release exists.

## Test strategy

Cover missing, older, matching and newer installed versions, locally edited managed content with matching versions, retired managed entries, unmanaged collisions, all-or-nothing preflight, dry-run and force. Cover version drift and unchanged lifecycle/index behavior. Exercise release selection with changed, unchanged and new blueprint documents against a previous tag and with no previous release. Use outcome-focused tests; do not test removed features by asserting their absence. Run the repository quality gates and Specle validation.

Update scans actual skill metadata without rejecting incomplete installed dependencies or lifecycle before planning. It projects all added, upgraded, removed and retained managed skills, then validates dependencies and lifecycle against that projected inventory before any writes. Malformed metadata still fails.

For `--force`, project the actual full replacement inventory and validate its dependencies and lifecycle before writes rather than retaining ordinary-update entries in the projection. Ordinary updates continue to validate the selective plan.

Force preview describes the full managed replacement and retirement plan rather than the selective version-based plan; it remains read-only and reflects the actual force behavior.
