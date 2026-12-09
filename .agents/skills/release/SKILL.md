---
name: release
description: >-
  Prepare a repository release commit after confirming no active change or open pull request remains.
usage: >-
  Use with an optional proposed version to prepare a release branch, version update, and authorised release commit.
---

# Prepare a release

Prepare one authorised release commit.

It does not push, open or update a pull request, tag, publish, or create a release.

## Release version

1. Inspect release tags on `origin` rather than assuming local tags are current. Identify the latest published `v<version>` tag using PEP 440 version ordering, obtain the tagged revision needed for comparison, and distinguish the absence of a release tag from a remote or Git failure. If no release tag exists, record that this is the first release; stop on a remote or Git failure or an inaccessible tag.
2. Review the changes since that release and their impact, including breaking changes. Recommend a likely next version and explain whether it is a major, minor or point release and why. Ask the user to confirm that version or specify a different one, and wait for their response before changing any version. If the user already explicitly supplied their chosen version, use that choice rather than asking again.
3. Validate and normalise the chosen version using PEP 440 and ensure it is greater than the latest published version when one exists. Read and retain the original `[project].version` for preflight; if the requested version is lower than it, report both and stop. Update `[project].version` in `pyproject.toml` to the chosen canonical version, and regenerate `uv.lock` with `uv lock` so the package version agrees. The project version is the authoritative version for all subsequent release preparation.

## Release documentation

Prepare release documentation before preflight, using the version recorded in `pyproject.toml` and the published origin tag identified above.

1. Compare each versioned managed skill and policy blueprint document with the previous release's tagged revision. For each document added or changed since that release, set its `specle_version` to the version in `pyproject.toml`; retain each unchanged document's existing version. If no previous release exists, set each versioned blueprint document to the chosen version. Do not modify unversioned non-managed resources or bump any API or schema version without user authorisation. Synchronise the corresponding installed managed copies and their version metadata when they match the blueprint apart from the version; if a copy has local content differences, preserve them and report the drift for user direction. A document version records the release where it last changed; changes between releases do not use separate revision identifiers.
2. Update `CHANGELOG.md` with significant user-facing changes since the previous release, excluding skill changes.
3. Update `CHANGELOG-SKILLS.md` for skill changes since the previous release:
   - Update the current skill versions table to the actual release mappings: retain unchanged versions without bold and show changed skill versions in bold. Add or remove skills as appropriate.
   - Add a release subtitle using the version in `pyproject.toml` and briefly describe each skill change.
4. Audit all other documentation and update it where appropriate, removing or correcting outdated and removed content.
5. Check `pyproject.toml` for completeness, including the correct Python version requirements and classifiers.

## Preflight

Perform every preflight check before creating the release branch.

1. Check for an active selected change. If one exists, report it and stop. Unselected queued changes do not block a release.
2. Query GitHub for open pull requests, including drafts. If any exists, report its number and URL and stop.
3. Confirm `[project].version` still matches the validated version chosen above and is greater than the previous published version when one exists and not lower than the original project version. If not, report the discrepancy and stop.
4. Confirm that `chore/release_<canonical-version>` does not already exist locally or remotely. If it exists, report it and stop; do not overwrite or reuse it implicitly.

## Prepare the release

1. Fetch, switch to, and fast-forward the configured delivery branch from its upstream, preserving prepared changes. If it cannot synchronise cleanly, stop. Confirm the prepared changelogs and blueprint version mappings still cover the actual release contents after synchronisation; update them if necessary using the version in `pyproject.toml`.
2. Create and switch to `chore/release_<canonical-version>`.
3. Show the complete proposed commit contents, including all staged, unstaged, and untracked non-ignored files. Do not classify any change as unrelated or exclude it for that reason.
4. Request explicit user authorisation to commit. If declined, leave the branch and prepared changes untouched.
5. On authorisation, stage all tracked changes and all untracked non-ignored files with `git add -A`, then create one commit titled `chore: release <canonical-version>`.
