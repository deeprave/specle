---
name: release-configuration
description: Establish project-specific release practices for release changes.
usage: Use when defining or executing release work.
specle_managed: true
specle_version: "1.0.0"
---

# Release configuration

Read project-owned release guidance, including `.agents/project/release.md` when present, and the configured delivery policy. Establish applicable facts with the user when missing: version selection and all version-bearing files, changelogs, release notes, required validation, branch and delivery procedures, and CI-triggered or manual tagging and publishing. Record confirmed project practices in project-owned guidance. Do not infer provider, publishing permissions or automatic release actions.

If a project-owned local release skill exists, reference it in the release story as a potentially more comprehensive procedure. After activation, applicable activities may be handed off to that skill. The skill is optional for straightforward configured releases. Do not recursively invoke a skill's release-definition entry point when the active release already exists. Follow the user's established authority for every external operation.
