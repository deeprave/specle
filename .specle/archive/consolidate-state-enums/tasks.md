# Tasks: Consolidate state enums

- [x] 1. Introduce authoritative string enums with a `from_string` class method and intrinsic groups, including applicable usage, condition, placeholder, default and terminal classifications, for change status, kind and all packaged managed skills (`src/specle/` enum module).
- [x] 2. Tighten the existing change-status 1.0 schema without changing its version, and align schema values with enum members (`src/specle/schemas/`, `src/specle/schema_registry.py`).
- [x] 3. Use enums throughout Python parsing, checks, and output for change-state reading, lifecycle decisions and skill-frontmatter metadata without altering wire strings or delivery events (`src/specle/change_state.py`, `src/specle/lifecycle.py`, `src/specle/inventory.py`).
- [x] 4. Use the managed-skill enum for Python parsing and output and consolidate packaged skill-name references and detect drift between the enum and packaged inventory without changing user-skill or collision handling (`src/specle/inventory.py`, installation and update consumers).
- [x] 5. Align new record authoring and packaged and installed workflow guidance with the existing schema while preserving immutable archives (`src/specle/blueprints/`, `.agents/skills/`, schema consumers).
- [x] 6. Document schema compatibility, supported values and managed skill alignment, and update CLI reporting to preserve clear invalid-record diagnostics (`docs/`, `src/specle/main.py`).
- [x] 7. Use enum groups for repeated production checks, remove unused classifications, and account for dynamically consumed enum members in the Vulture configuration without using tests to satisfy the scanner (`src/specle/`, Vulture configuration).
- [x] 8. Format enum-backed lifecycle and skill diagnostics as plain strings, including nested lifecycle states (`src/specle/inventory.py`).
- [x] 9. Restrict lifecycle selectors to workflow-supported kinds and reject unsupported status values in metadata parsing (`src/specle/inventory.py`, enum groups).
- [x] 10. Validate schema structure before enum parity and cover the 1.0 schema contract, export, enum drift and CLI diagnostics (`src/specle/schema_registry.py`, schema and CLI tests).
- [x] 11. Convert newly added enum and schema tests that perform filesystem I/O to async tests using `anyio.Path`, preserving their behavioural coverage (`tests/test_state_enums.py`, `tests/test_schema_registry.py`, `tests/test_main.py`).
