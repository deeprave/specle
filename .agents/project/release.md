# Release guidance

The project-owned [`release` skill](../skills/release/SKILL.md) is the detailed procedure for preparing a Specle release. Release specs reference it and retain their own scope, requirements and tasks.

The package version is managed in `pyproject.toml`; regenerate `uv.lock` when updating it. Update `CHANGELOG.md` for user-facing changes and `CHANGELOG-SKILLS.md` for managed skill history as described by the local skill. Managed document versions are updated during release preparation.

Delivery follows [delivery guidance](delivery.md). The `Build and Publish` GitHub Actions workflow is manually dispatched from `main`; it validates the selected commit, publishes to PyPI and creates a GitHub release. Completing or merging a release spec does not itself authorise dispatching that workflow, tagging or publishing.
