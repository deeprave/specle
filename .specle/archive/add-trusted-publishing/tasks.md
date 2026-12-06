# Tasks: Add trusted publishing

- [x] 1. Add `.github/workflows/publish.yml` from the ghbot release-workflow model, adapting only the `Test` gate and pinned action revisions while retaining validation, OIDC publication, and release sequencing. Directly inspect the completed workflow and run workflow linting; do not create or run workflow-specific tests. Files: `.github/workflows/publish.yml`.
- [x] 2. Remove every test that launches Git directly or through the application: delete the status-command and session-registry test modules. Do not replace them with Git test helpers, fixtures, isolation wrappers, mocks, or workflow tests. Files: `tests/test_session_registry.py`, `tests/test_status_command.py`.
