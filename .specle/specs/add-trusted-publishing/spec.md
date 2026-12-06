# Add trusted publishing

## Problem

Specle has no automated, credential-free path to publish the package that the online installer retrieves. Maintainers need a controlled release workflow that publishes the repository-declared version only after that exact commit has passed CI.

## Goal

Add `.github/workflows/publish.yml`: a manually dispatched PyPI OIDC trusted-publishing workflow. It must derive the package version from `pyproject.toml`, require a successful `Test` workflow run for the exact dispatch commit on `main`, publish without a PyPI environment, and create the corresponding GitHub release only after publication succeeds.

## Direction

Follow ghbot's release-workflow structure: validate the dispatched commit and derived `v<version>` tag, build with uv, publish with `uv publish --trusted-publishing always`, then create the release. The PyPI trusted-publisher registration is an external prerequisite; this change supplies the GitHub Actions configuration only and must not store a PyPI token or select a GitHub Actions environment.

## Verification

Validate the workflow syntax and repository checks. Inspect the workflow to confirm the exact-SHA `Test` gate, `pyproject.toml` version derivation, OIDC-only publication permissions, absence of an environment, and publication-before-release dependency.
