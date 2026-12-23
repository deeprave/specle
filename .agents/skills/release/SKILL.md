---
name: release
description: >-
  Prepare a repository release using the release change lifecycle.
usage: >-
  Use with an optional proposed version to define or resume a release-<version> change, or carry out release activities for the selected release change.
---

# Prepare a release change

Prepare a repository release through a `release` change. A release is not an unrecorded branch operation: its scope, tasks, verification, review, delivery evidence, and completion belong to the release change.

This skill establishes or resumes the release change and then uses the ordinary lifecycle. It does not replace `define`, `activate`, `build`, `verify`, `review`, `commit`, or `complete`; it does not push, open or update a pull request, tag, publish, or create a release directly.

## Short operation locks

Use `--changes --archive` for the bounded active and archived name check and record creation; release before user decisions or invoking lifecycle skills. Use the `operation-locks` workflow.

## Availability

Before identifying a release version or creating a record, inspect `.specle/current-change` and `.specle/current-sidecars`. A selected `release` may use this skill for its existing release activities without defining or activating it again. Otherwise require no selected change or active sidecar before creating a release; report any conflicting work and stop.

When handling an already selected release, read its confirmed version and prior-release context from its change record and project guidance. Keep that change's identity, skip version selection and record establishment, and carry out only the activities requested by its calling lifecycle stage. Do not repeat remote tag discovery or version confirmation unless needed for the requested activity or the recorded context is insufficient; in that case report the missing information and obtain it as appropriate. Do not define or activate another release.

## Release version

1. Inspect release tags on `origin` rather than assuming local tags are current. Identify the latest published `v<version>` tag using PEP 440 version ordering, obtain the tagged revision needed for comparison, and distinguish the absence of a release tag from a remote or Git failure. If no release tag exists, record that this is the first release; stop on a remote or Git failure or an inaccessible tag.
2. Review the changes since that release and their impact, including breaking changes. Recommend a likely next version and explain whether it is a major, minor or point release and why. Ask the user to confirm that version or specify a different one, and wait for their response before changing any version. If the user already explicitly supplied their chosen version, use that choice rather than asking again.
3. Validate and normalise the chosen version using PEP 440 and ensure it is greater than the latest published version when one exists. Read and retain the original `[project].version` for preflight; if the requested version is lower than it, report both and stop. Do not update release files yet: the release change owns those implementation activities.

## Establish the release change

Derive the change name by prefixing the canonical version with `release-` and replacing its separators with hyphens. Inspect both active and archived records with that exact name.

1. If no record exists, invoke `define release release-<version>`. Its `story.md` and minimal `requirements.md` record the confirmed version, prior-release tag comparison, selected delivery branch `chore/release_<canonical-version>`, and applicable release activities. Its task plan makes each applicable activity explicit.
2. If an active record exists, do not create or replace it. If it is the selected release, return to its calling workflow and carry out the applicable activities below without invoking `define` or `activate` again. Otherwise reuse its recorded scope and invoke its applicable lifecycle owner.
3. If an archived record exists, do not reconstruct or modify it. Report its delivery evidence and use its recorded next or terminal state rather than creating a duplicate release change.
4. For a newly defined or activation-eligible record, invoke `activate <release-name>` and follow the release lifecycle. Preserve activation's explanation and confirmation boundary and every later authorisation boundary.

## Release documentation

The release change must plan and execute the following activities using the confirmed version and published origin tag. These are implementation tasks of the release change, not work performed before it is defined or activated.

1. Update `[project].version` in `pyproject.toml` to the canonical version and regenerate `uv.lock` so the package version agrees.
2. Compare each versioned managed skill, policy and workflow blueprint document with the previous release's tagged revision. For each document added or changed since that release, set its `specle_version` to the version in `pyproject.toml`; retain each unchanged document's existing version. If no previous release exists, set each versioned blueprint document to the chosen version. Do not modify unversioned non-managed resources or bump any API or schema version without user authorisation. Synchronise the corresponding installed managed copies and their version metadata when they match the blueprint apart from the version; if a copy has local content differences, preserve them and report the drift for user direction. A document version records the release where it last changed; changes between releases do not use separate revision identifiers.
3. Update `CHANGELOG.md` with significant user-facing changes since the previous release, excluding skill changes.
4. Update `CHANGELOG-SKILLS.md` for skill changes since the previous release:
   - Update the current skill versions table to the actual release mappings: retain unchanged versions without bold and show changed skill versions in bold. Add newly managed skills; retain retired skill rows and show *retired* in their version cells. Keep previous names in the column immediately after each current skill name. Preserve historical entries.
   - Add a release subtitle using the version in `pyproject.toml` and briefly describe each skill change.
5. Audit all other documentation and update it where appropriate, removing or correcting outdated and removed content.
6. Check `pyproject.toml` for completeness, including the correct Python version requirements and classifiers.

## Preflight

Perform every preflight check as part of the active release change before its delivery stage.

1. Query GitHub for open pull requests, including drafts. If any exists, report its number and URL and stop.
2. Confirm `[project].version` still matches the validated version chosen above and is greater than the previous published version when one exists and not lower than the original project version. If not, report the discrepancy and stop.
3. Confirm that `chore/release_<canonical-version>` does not already exist locally or remotely. If it exists, report it and stop; do not overwrite or reuse it implicitly.

## Deliver the release change

Use `commit` for the approved release. Its delivery plan must use `chore/release_<canonical-version>`, show the complete proposed commit contents including every staged, unstaged, and untracked non-ignored file, request explicit authorisation, and commit the authorised release as `chore: release <canonical-version>`. `commit` records delivery evidence; `complete` finalises delivery and `sync` archives the terminal record.
