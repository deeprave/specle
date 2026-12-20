---
name: release
description: >-
  Prepare a repository release as a normal Specle change after confirming no active spec or sidecar remains.
usage: >-
  Use with an optional proposed version to define or resume a release-<version> Specle change and run it through the normal lifecycle.
---

# Prepare a release change

Prepare a repository release through a normal Specle change. A release is not an unrecorded branch operation: its scope, tasks, verification, review, delivery evidence, and completion belong to `release-<version>`.

This skill establishes or resumes the release change and then uses the ordinary lifecycle. It does not replace `define`, `activate`, `build`, `verify`, `review`, `commit`, or `complete`; it does not push, open or update a pull request, tag, publish, or create a release directly.

## Short operation locks

Use `--specs --archive` for the bounded active and archived name check and record creation; release before user decisions or invoking lifecycle skills. Use the `operation-locks` workflow.

## Availability

Before identifying a release version or creating a record, inspect `.specle/current-change` and `.specle/current-sidecars`. Require that neither names an active spec or sidecar. If either does, report its name and recorded lifecycle state, then stop without defining, selecting, or modifying a release change.

## Release version

1. Inspect release tags on `origin` rather than assuming local tags are current. Identify the latest published `v<version>` tag using PEP 440 version ordering, obtain the tagged revision needed for comparison, and distinguish the absence of a release tag from a remote or Git failure. If no release tag exists, record that this is the first release; stop on a remote or Git failure or an inaccessible tag.
2. Review the changes since that release and their impact, including breaking changes. Recommend a likely next version and explain whether it is a major, minor or point release and why. Ask the user to confirm that version or specify a different one, and wait for their response before changing any version. If the user already explicitly supplied their chosen version, use that choice rather than asking again.
3. Validate and normalise the chosen version using PEP 440 and ensure it is greater than the latest published version when one exists. Read and retain the original `[project].version` for preflight; if the requested version is lower than it, report both and stop. Do not update release files yet: the release change owns those implementation activities.

## Establish the release change

Derive the change name by prefixing the canonical version with `release-` and replacing its separators with hyphens. Inspect both active and archived records with that exact name.

1. If no record exists, invoke `define` for a normal `change` named `release-<version>`. Its `spec.md` and `requirements.md` must record the confirmed version, prior-release tag comparison, selected delivery branch `chore/release_<canonical-version>`, and every release activity below. Its future task plan must make each applicable activity explicit.
2. If an active record exists, do not create or replace it. Reuse its recorded scope and invoke its applicable lifecycle owner. A `defined`, `estimated`, `designed`, `planned`, or `distilled` normal release change is eligible for named `activate`; a later state continues through its recorded next action.
3. If an archived record exists, do not reconstruct or modify it. Report its delivery evidence and use its recorded next or terminal state rather than creating a duplicate release change.
4. For a newly defined or activation-eligible record, invoke `activate <release-name>` and execute the release through the normal planning, build, verification, review, commit, and completion stages. Preserve activation's explanation and confirmation boundary and every later authorisation boundary.

## Release documentation

The release change must plan and execute the following activities using the confirmed version and published origin tag. These are implementation tasks of the release change, not work performed before it is defined or activated.

1. Update `[project].version` in `pyproject.toml` to the canonical version and regenerate `uv.lock` so the package version agrees.
2. Compare each versioned managed skill, policy and workflow blueprint document with the previous release's tagged revision. For each document added or changed since that release, set its `specle_version` to the version in `pyproject.toml`; retain each unchanged document's existing version. If no previous release exists, set each versioned blueprint document to the chosen version. Do not modify unversioned non-managed resources or bump any API or schema version without user authorisation. Synchronise the corresponding installed managed copies and their version metadata when they match the blueprint apart from the version; if a copy has local content differences, preserve them and report the drift for user direction. A document version records the release where it last changed; changes between releases do not use separate revision identifiers.
3. Update `CHANGELOG.md` with significant user-facing changes since the previous release, excluding skill changes.
4. Update `CHANGELOG-SKILLS.md` for skill changes since the previous release:
   - Update the current skill versions table to the actual release mappings: retain unchanged versions without bold and show changed skill versions in bold. Add newly managed skills; retain retired skill rows and show *retired* in their version cells. Preserve historical entries.
   - Add a release subtitle using the version in `pyproject.toml` and briefly describe each skill change.
5. Audit all other documentation and update it where appropriate, removing or correcting outdated and removed content.
6. Check `pyproject.toml` for completeness, including the correct Python version requirements and classifiers.

## Preflight

Perform every preflight check as part of the active release change before its delivery stage.

1. Query GitHub for open pull requests, including drafts. If any exists, report its number and URL and stop.
2. Confirm `[project].version` still matches the validated version chosen above and is greater than the previous published version when one exists and not lower than the original project version. If not, report the discrepancy and stop.
3. Confirm that `chore/release_<canonical-version>` does not already exist locally or remotely. If it exists, report it and stop; do not overwrite or reuse it implicitly.

## Deliver the release change

Use the normal `commit` skill for the approved release change. Its delivery plan must use `chore/release_<canonical-version>`, show the complete proposed commit contents including every staged, unstaged, and untracked non-ignored file, request explicit authorisation, and commit the authorised release as `chore: release <canonical-version>`. `commit` records the release delivery evidence in the release change; `complete` owns archival finalisation on that delivery path.
