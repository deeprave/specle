# Testing guidance

Every accepted change must run the project's required quality gates:

- `pytest`
- `ruff check`
- `ruff format`
- `ty`

Run these tools through `uv` using the repository's configured invocations. Use test-first development for behaviour changes in accordance with the shared testing steering.

Tests use pytest and live under `tests/`; CI runs them on Python 3.13, 3.14 and 3.15. No numerical coverage threshold is established.

Specle’s skills and guidance documents are product artifacts, so tests may cover them. Tests should check meaningful outcomes or contracts and avoid depending on incidental exact wording. Do not write tests that assert the absence of nonexistent, removed or renamed commands, skills, class names or structures. Test supported behaviour instead.
