# Add trusted publishing

## Problem

Specle has no automated, credential-free path to publish the package that the online installer retrieves. Maintainers need a controlled release workflow that publishes the repository-declared version only after that exact commit has passed CI. Its test suite also invokes Git as a subprocess, which can target the active repository when Git environment variables are inherited.

## Goal

Add `.github/workflows/publish.yml`: a manually dispatched PyPI OIDC trusted-publishing workflow. It must derive the package version from `pyproject.toml`, require a successful `Test` workflow run for the exact dispatch commit on `main`, publish without a PyPI environment, and create the corresponding GitHub release only after publication succeeds. Remove every test that invokes Git as a subprocess so test execution cannot mutate a repository through inherited Git environment variables.

## Direction

Use the established `/Users/davidn/Code/ghbot/.github/workflows/python-release-publish.yml` structure as the exact model, adapting only Specle-specific workflow identity (`Test`), pinned action revisions, and repository/package names. Preserve its validation, OIDC permissions, exact tag-and-release preflight, and explicit `--repo "$GITHUB_REPOSITORY"` release command. Do not add or run tests for workflow YAML; validate the workflow directly and run the established repository quality gates.

The PyPI trusted-publisher registration is an external prerequisite; this change supplies GitHub Actions configuration only and must not store a PyPI token or select a GitHub Actions environment.

Remove the status-command and session-registry test modules without replacement because they invoke Git directly or through the application under test. Git subprocesses are forbidden in tests; do not replace them with a test helper, fixture, test-only isolation layer, or mock-based substitute.

## Verification

Inspect the workflow directly to confirm the exact-SHA `Test` gate, `pyproject.toml` version derivation, OIDC-only publication permissions, absence of an environment, tag-and-release preflight, explicit release repository, and publication-before-release dependency. Confirm no remaining test uses Git as a subprocess, then run workflow linting and the repository's established Python quality gates while confirming the local Git configuration remains unchanged.
