# Tasks: Fix agent document formatting

- [x] 1. Establish the narrow manual formatter verification procedure for package-managed Markdown, YAML and JSON. Files: formatter command documentation or helper, if needed.
  - [x] 1.1 Make the invocation independent of target-host configuration and preserve existing Markdown prose wrapping.
  - [x] 1.2 Verify the reported onboarding marker, frontmatter, nested-list continuation, unwrapped prose and skill-index cases without adding formatting-specific automated tests.
  - [x] 1.3 Manually verify fresh installation and update normalise the onboarding marker's following blank line without rewriting unrelated shared guidance.

- [x] 2. Format the canonical package-owned blueprint resources and synchronise their managed `.agents/` counterparts. Files: `src/specle/blueprints/`, `.agents/`.
  - [x] 2.1 Preserve every frontmatter value, lifecycle instruction, fenced example and document meaning.
  - [x] 2.2 Limit edits to the managed resource inventory; do not reformat project-owned or unmanaged documents.

- [x] 3. Unify skill-index JSON rendering across installation, update and explicit regeneration. Files: `src/specle/inventory.py`, `src/specle/main.py`.
  - [x] 3.1 Keep the existing JSON data, ordering, newline and atomic replacement behaviour while producing the selected formatter-compatible layout.

- [x] 4. Normalise the legacy onboarding marker during shared-agent-workflow bootstrap. Files: `src/specle/bootstrap.py`.
  - [x] 4.1 Add the newline only when the complete canonical fenced onboarding block is present, preserving all other existing shared-agent-workflow content.

- [x] 5. Verify source and freshly installed and updated managed output. Files: project tooling and disposable target.
  - [x] 5.1 Run the focused manual formatter check, installation/update/index exercises, document checks, `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, and `uv run ty check`.
