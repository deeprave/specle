# Capability proposal: Add trusted publishing

## Updated capabilities

### Project quality and release preparation

Add a release-publication requirement while preserving the existing project-quality and release-preparation requirements and scenarios.

#### Requirement: Publish a prepared release through trusted publishing

The repository SHALL provide a manually dispatched publication workflow that releases only the exact validated `main` commit. It SHALL derive the package version from `pyproject.toml`, require a successful exact-SHA `Test` run, publish with PyPI OIDC through `uv publish --trusted-publishing always`, and create the matching GitHub release only after publication succeeds. The workflow SHALL not use a stored package-upload credential or a GitHub Actions environment.

#### Scenario: Publish a validated release

- **WHEN** a maintainer dispatches the publication workflow from a `main` commit with a successful matching `Test` run and an unreleased project version
- **THEN** the workflow builds and publishes that commit through PyPI trusted publishing and creates its generated-notes `v<version>` GitHub release

#### Scenario: Reject an ineligible release

- **WHEN** the dispatch is not from `main`, the exact dispatch SHA lacks a successful `Test` run, or the derived tag or release already exists
- **THEN** the workflow fails before package publication or GitHub release creation

Sources: `add-trusted-publishing` requirements, design, and tasks.
