# Tasks

- [x] 1. Add behaviour-focused tests for Markdown table rendering, including escaping, optional columns and empty records; implement the reusable formatting primitive where appropriate.
- [x] 2. Add CLI tests for active and archived Markdown inventory and mutually exclusive format flags; connect `--markdown` to the existing inventory snapshot and renderer.
- [x] 3. Verify existing TSV, CSV, JSON and `status --markdown` output remain unchanged; share formatting with status only where it preserves its behaviour and is genuinely useful.
- [x] 4. Update CLI help and relevant user-facing documentation for `specle specs --markdown`.
- [x] 5. Run applicable project quality gates and reconcile the implementation against the requirements and capability proposal.
- [x] 6. Use an asynchronous anyio.Path write for the conditional-columns test registry fixture and verify the test.
