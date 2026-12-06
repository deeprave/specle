# Design: Add trusted publishing

## Overview

Add a manual `.github/workflows/publish.yml` using the ghbot release workflow as its exact structural model. The only adaptations are the `Test` gate, Specle's pinned action revisions, and the package/repository context supplied by GitHub Actions. Remove existing tests that execute Git so the release gate is backed by a test suite that cannot mutate repository metadata.

## Architecture

```text
workflow_dispatch at a selected SHA
  -> validate-release: checkout SHA, require main + successful Test at SHA,
     derive version/tag, reject existing tag or release
  -> publish: checkout SHA, install uv, build, OIDC publish
  -> create-release: create generated-notes release at the selected SHA
```

## Workflow contract

- Top-level `contents: read` is retained from the model.
- `validate-release` also grants `actions: read`, checks out `${{ github.sha }}`, and calls `gh run list` for the `Test` workflow on `main` at `${GITHUB_SHA}`. The successful-run predicate is exact and rejects missing or unsuccessful CI.
- Version extraction uses Python's `tomllib` to read `[project].version` from `pyproject.toml`; the job emits both the version and `v<version>` tag.
- The ghbot `actions/github-script` preflight is retained verbatim in behavior: only HTTP 404 means an absent tag or release; all other lookup failures are rethrown. `actions/github-script` is pinned to `3a2844b7e9c422d3c10d287c895573f7108da1b3` (`v9`).
- `publish` receives `contents: read` for checkout and `id-token: write` for PyPI OIDC. It has no environment, credential, package token, or `PYPI_*` secret.
- `create-release` depends on both validation and publishing, receives only `contents: write`, and uses `gh release create "$TAG" --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" --generate-notes`.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Dispatch is not from `main` | Validation exits before build or publication. |
| `Test` did not succeed for the dispatch SHA | Validation exits before build or publication. |
| Existing Git tag or GitHub release | Validation exits before build or publication. |
| API failure other than 404 | The preflight rethrows it; publication does not start. |
| Build or OIDC publishing fails | The release job is not eligible to run. |
| GitHub release creation fails | Publication remains complete; the failed release job is visible for maintainer recovery. |
| A test requires Git subprocess behaviour directly or through the application | Remove it; do not add an isolation wrapper, fixture, or mock-based substitute. |

## Capability impact

No current Specle capability record changes. This adds repository-release automation rather than user-facing package or workflow-skill behaviour.

## Test strategy

Do not implement or run workflow-specific tests, per the user directive and ghbot model. Do not implement tests that launch Git directly or through the application. Inspect workflow structure directly; confirm the status-command and session-registry test modules are absent; run `actionlint` and the established `uv` quality gates (`pytest`, `ruff check`, `ruff format`, and `ty`); then confirm the local Git configuration remains unchanged.
