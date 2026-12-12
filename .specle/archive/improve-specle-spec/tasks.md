# Tasks: Improve the spec and capability commands

- [x] 1. Cover shared optional-spec resolution and read-only current-context rendering in `tests/test_spec_artifacts.py`.
  - [x] 1.1 Add or reconcile async tests for selected fallback, explicit active and archived lookup, no-selection diagnostics, bare context, registry-order sidecars, and stale registry diagnostics.
  - [x] 1.2 Implement or correct the shared resolver and ordered sidecar reader in `src/specle/change_state.py` without changing the existing sorted-reader contract.
  - [x] 1.3 Add a regression test for an unreadable sidecar registry, asserting the established diagnostic and no mutation.

- [x] 2. Cover and implement named `spec` defaults and spec artifact selection in `tests/test_spec_artifacts.py` and `src/specle/main.py`.
  - [x] 2.1 Add regression tests proving `specle spec <SPEC>` displays that record's `spec.md`, all retained artifact flags use selected fallback, and absent artifacts name both the spec and filename.
  - [x] 2.2 Implement or correct parser and display dispatch so named and selected spec artifact views share one resolver and never perform capability lookup.

- [x] 3. Cover and implement available-artifact listing in `tests/test_spec_artifacts.py`, `src/specle/main.py`, and `SPECLE-CLI.md`.
  - [x] 3.1 Add tests for selected and explicit `--list`, no-selection diagnostics, mutual exclusion, missing/unreadable omission, and standard order: spec, requirements, estimate, design, capabilities, tasks, status.
  - [x] 3.2 Implement or correct the read-only listing and document its syntax and output contract.

- [x] 4. Cover and implement dedicated capability browsing in `tests/test_spec_artifacts.py`, `src/specle/main.py`, and `SPECLE-CLI.md`.
  - [x] 4.1 Add tests for deterministic empty and populated listings, named capability display, invalid names, missing files, unreadable content, and command help.
  - [x] 4.2 Implement or correct `specle capability [name]`, reusing safe regular-file reading and deterministic capability-directory enumeration.

- [x] 5. Verify the completed change.
  - [x] 5.1 Run the focused artifact tests and manual CLI examples for named default display, missing artifacts, and `--list`.
  - [x] 5.2 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, and `uv run specle validate . --verbose`; resolve failures within this change.

- [x] 6. Add reviewer guidance and remove obsolete-interface rejection coverage.
  - [x] 6.1 Add `.specle/specs/README.md` explaining active records, proposed `capabilities.md` deltas, the current ledger, and Complete's application step.
  - [x] 6.2 Add the conditional PR Notes guidance to `.agents/project/delivery.md` and remove the test that asserts rejection of `--capability`.
  - [x] 6.3 Run focused and repository quality checks for the documentation and test update.

- [x] 7. Prohibit non-existence tests in Design planning.
  - [x] 7.1 Update the installed and blueprint Design skills with identical supported-behaviour-only and negative-existence-test prohibition language.
  - [x] 7.2 Verify managed-skill metadata and resource alignment, then run the repository quality checks.
