# Tasks: Fix auto-merge and Markdown lint

- [x] 1. Establish the GitHub PR-level rollup and merge-state API and inspect its documented behaviour without creating workflow or workflow-helper tests.
- [x] 2. Correct the Dependabot workflow with reusable top-level branch and delay settings and bounded waiting on PR-level status. File: `.github/workflows/dependabot-automerge.yml`.
- [x] 3. Resolve the README icon's Markdown lint conflict narrowly while preserving its centred presentation and absolute URL. Files: `README.md` or `.markdownlint-cli2.yaml`.
- [x] 4. Run existing project and documentation quality gates and inspect workflow configuration without creating workflow, workflow-helper or formatting-only tests or project-local Node modules.
- [x] 5. Wait for a blocked PR to become ready within the configured 15-minute status timeout, while stopping on CI failure or error.
