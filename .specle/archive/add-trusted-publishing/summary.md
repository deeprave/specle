# Summary: Trusted publishing

## Summary

Specle now has a manually dispatched PyPI trusted-publishing workflow for validated `main` commits.

## Outcome

The workflow derives the package version from `pyproject.toml`, requires a successful `Test` run for the exact dispatch SHA, rejects existing tags and releases, publishes with PyPI OIDC, and creates the matching GitHub release only after publication succeeds.

## What changed

- Added `.github/workflows/publish.yml`, following ghbot's proven release-workflow structure with Specle's pinned action revisions and `Test` workflow gate.
- Removed the status-command and session-registry test modules so tests cannot invoke Git directly or through the application.

## Key decisions and limits

The workflow intentionally has no GitHub Actions environment or stored PyPI credential. Workflow-specific tests and Git-invoking tests are prohibited; direct workflow inspection, action linting, and the existing quality gates provide verification. External review concerns about concurrent dispatches and post-publish recovery were declined as scope expansions beyond the required ghbot model.
