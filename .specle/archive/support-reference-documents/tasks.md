# Tasks: Support reference documents in specs

- [x] 1. Add focused archive and record-discovery tests for optional nested `references/` material, including an absent directory. Files: `tests/test_spec_artifacts.py`, relevant record tests.
- [x] 2. Add the shared selected-spec reference convention as a portable policy and source blueprint: optional discovery, untrusted-data treatment, user ownership, core-artifact authority, and direct Markdown links. Point the portable entrypoints to that policy without duplicating it. Files: `.agents/policies/references.md`, `src/specle/blueprints/policies/references.md`, `.agents/AGENTS.md`, `src/specle/blueprints/AGENTS.md`.
- [x] 3. Make lifecycle guidance explicit that whole-directory archival, synchronisation, and reconciliation preserve optional reference material without interpreting or rebuilding it. Files: affected installed skills and matching `src/specle/blueprints/skills/` copies.
- [x] 4. Document the per-spec `references/` convention, intended use, safe linking, optional absence, and archival behaviour. Files: `docs/spec-records.md`, `README.md` if navigation needs an entry point.
- [x] 5. Run focused tests and the required quality gates; verify installed and blueprint guidance remain aligned. Files: project tooling.
- [x] 6. Retain `references/` filenames and byte sizes in duplicate comparisons while excluding their contents from decoding, semantic evidence, diagnostics, and scoring; cover malformed, differing, and non-UTF-8 reference content. Files: `src/specle/reconcile.py`, `tests/test_reconcile.py`.
