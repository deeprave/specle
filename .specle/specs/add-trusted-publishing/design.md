# Design: Add trusted publishing

## Overview

Add `.github/workflows/publish.yml` as a manually dispatched release workflow. It will bind every release operation to the dispatch SHA, verify that `Test` has already succeeded for that same SHA on `main`, derive the release identity from the checked-out `pyproject.toml`, publish through PyPI OIDC, and only then create the matching GitHub release.

Affected capability: **MODIFIED — Project quality and release preparation.** The existing capability covers local release preparation. This change adds the repository-owned, credential-free publication workflow; it does not alter the local release skill or claim that PyPI trusted-publisher registration is configured.

## Architecture

```text
workflow_dispatch on main at dispatch SHA
  -> validate
       checkout dispatch SHA
       reject non-main dispatch
       read project.version and form v<version>
       query completed Actions runs for successful Test on main + exact SHA
       reject existing GitHub release or tag
  -> publish (needs validate)
       checkout dispatch SHA
       uv build
       OIDC: uv publish --trusted-publishing always
  -> release (needs validate, publish)
       create v<version> release at dispatch SHA with generated notes
```

The validation job exports the immutable dispatch SHA, version, and tag through job outputs. Downstream jobs use those outputs rather than recomputing values from a possibly different ref.

## Workflow jobs and permissions

The workflow uses `workflow_dispatch` without a version input. It checks out `${{ github.sha }}` in each job, ensuring the version and built package originate from the dispatch commit.

`validate` receives only the read permissions needed to inspect actions, releases, and tags. It verifies `github.ref == 'refs/heads/main'`, reads `[project].version` with Python's TOML parser from the checked-out `pyproject.toml`, and writes `sha`, `version`, and `tag` to `GITHUB_OUTPUT`. It queries the Actions runs API with the dispatch SHA and accepts only a completed run named `Test` whose head branch is `main` and conclusion is `success`. It then fails if either the derived release or tag exists.

`publish` depends on `validate`, grants `id-token: write` and only the read access otherwise required to check out the source, installs the pinned `astral-sh/setup-uv` revision used by existing workflows, runs `uv build`, and runs `uv publish --trusted-publishing always`. It declares no environment and references no PyPI token or upload secret.

`release` depends on both earlier jobs, grants `contents: write`, and creates the derived tag and release for the validation output SHA with generated release notes. Keeping this in a separate dependent job ensures a failed build or publish cannot create a GitHub release.

All third-party actions reuse the repository's current SHA-pinned revisions. GitHub CLI and API requests use the automatically supplied GitHub token rather than stored publishing credentials.

## API and data

Validation consumes GitHub's Actions runs, release, and Git-reference APIs. The relevant values are:

- Dispatch ref and SHA from `github.ref` and `github.sha`.
- `project.version` from the dispatch checkout's `pyproject.toml`.
- `tag` as the literal `v` prefix followed by that version.
- A qualifying test run with `name: Test`, `head_branch: main`, `head_sha` equal to the dispatch SHA, and `conclusion: success`.

The validation job publishes `sha`, `version`, and `tag` as job outputs. The publish and release jobs consume them as immutable inputs.

## Error handling

| Failure | Behaviour |
| --- | --- |
| Dispatch is not on `main` | Validation fails before any build, publication, or release action. |
| No qualifying exact-SHA `Test` run exists | Validation fails closed. |
| Version cannot be read | Validation fails; no fallback or manual version is accepted. |
| Tag or release exists | Validation fails before publication, preventing a duplicate release. |
| Build or OIDC publishing fails | The publish job fails and the release job does not run. |
| Release creation fails | Publication remains complete, while GitHub reports the failed release step for explicit maintainer recovery. |

## Report and output rendering

The workflow exposes the validated version and tag in job outputs and step logs. GitHub Actions presents the three jobs as `validate`, `publish`, and `release`, making the gate and any failed release phase directly visible in the run summary.

## Test strategy

- Validate workflow YAML and inspect the workflow structure for the manual trigger, dispatch-SHA checkouts, exact-SHA `Test` gate, TOML version extraction, duplicate release and tag rejection, OIDC-only `uv publish --trusted-publishing always`, absence of an environment, and release dependency on publication.
- Run the repository quality gates: `uv run --frozen pytest`, `uv run --frozen ruff check .`, `uv run --frozen ruff format --check .`, and `uv run --frozen ty check`.
- Run the repository's Specle validation appropriate to the change artifacts before verification.
