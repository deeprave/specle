# Requirements: Add trusted publishing

## Context

The online installer installs the published `specle` package through uv. A release workflow must publish that package safely and reproducibly without a stored package-upload credential.

## Definitions

- **Dispatch commit:** the GitHub SHA selected when the manual workflow is dispatched.
- **Exact-SHA Test gate:** a successful run of the repository's workflow named `Test`, on `main`, whose commit equals the dispatch commit.
- **Trusted publishing:** PyPI's GitHub Actions OIDC exchange, initiated by `uv publish --trusted-publishing always`.

## Requirements

### Requirement 1: Validate a releasable commit

**User Story:** As a maintainer, I want publication restricted to an exact, verified `main` commit so an unvalidated or already released version cannot be published.

#### Acceptance Criteria

1. The repository SHALL provide a manually dispatched workflow at `.github/workflows/publish.yml`.
2. The workflow SHALL check out the dispatch commit and reject dispatches outside `refs/heads/main`.
3. The validation job SHALL require a successful `Test` workflow run for the exact dispatch SHA on `main`.
4. The workflow SHALL read `[project].version` from `pyproject.toml` and expose both that version and its `v<version>` tag.
5. The workflow SHALL reject the release when either the derived GitHub release or Git tag already exists, distinguishing that absence from lookup failures.

### Requirement 2: Publish through PyPI OIDC trusted publishing

**User Story:** As a maintainer, I want the workflow to publish with an ephemeral OIDC identity rather than a stored PyPI credential.

#### Acceptance Criteria

1. The publish job SHALL build the package with `uv build` from the dispatch commit.
2. The publish job SHALL run `uv publish --trusted-publishing always`.
3. The publish job SHALL grant `contents: read` and `id-token: write` and no package-upload token SHALL be stored in the workflow.
4. The workflow SHALL NOT declare, select, or require a GitHub Actions environment, including a PyPI environment.

### Requirement 3: Create the matching GitHub release

**User Story:** As a maintainer, I want a GitHub release created only for a package that has actually published.

#### Acceptance Criteria

1. The release-creation job SHALL depend on successful validation and publication.
2. The job SHALL create the derived `v<version>` release against the dispatch commit with generated release notes, explicitly addressing `$GITHUB_REPOSITORY`.

### Requirement 4: Remove Git subprocesses from tests

**User Story:** As a maintainer, I want the test suite unable to invoke Git as a subprocess so running tests cannot accidentally mutate the active repository through inherited Git environment variables.

#### Acceptance Criteria

1. The repository SHALL remove every test that invokes the Git executable directly or through the application under test.
2. The repository SHALL remove the status-command and session-registry test modules without a replacement Git test helper, fixture, isolation layer, or mock-based substitute.
3. The remaining test suite SHALL run without invoking Git as a subprocess, and the local Git configuration SHALL remain unchanged after the test run.

## Non-Functional Requirements

- The workflow must use current pinned action revisions consistent with this repository's existing workflows.
- PyPI trusted-publisher registration remains an external setup step and must name `publish.yml` without an environment.
- Do not implement or run workflow-specific tests; inspect the workflow directly and use the established project quality gates.
- Do not implement Git subprocesses in tests, including through shared fixtures, helpers, or test-only isolation wrappers.
