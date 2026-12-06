# Tasks: Add trusted publishing

- [x] 1. Add focused workflow-contract coverage for the manual dispatch trigger, exact-SHA `Test` gate, version/tag derivation, OIDC publication, no-environment policy, and publication-before-release dependency. (`tests/test_publish_workflow.py`)
- [x] 2. Add `.github/workflows/publish.yml` to validate the dispatched `main` commit and unique release identity, build and publish with PyPI OIDC, then create the generated-notes GitHub release. (`.github/workflows/publish.yml`)
- [x] 3. Validate the workflow contract and run the required Specle and project quality checks. (`.github/workflows/publish.yml`, `.specle/specs/add-trusted-publishing/`)
- [x] 4. Isolate status-command temporary Git repositories from the inherited hook environment so the delivery gate can run safely. (`tests/test_status_command.py`)
