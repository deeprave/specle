# Tasks: Completed review-dispatch status

- [x] 1. Add focused tests in `tests/test_lifecycle.py` and relevant change-record validation tests for `complete` and `completed`, mixed dispatches, active and archived records, retry and unresolved or unknown states.
- [x] 2. Update review-dispatch validation and lifecycle readers in `src/specle/change_record.py` and `src/specle/lifecycle.py` to recognise both terminal spellings without changing other completion states.
- [x] 3. Update managed review and resolve guidance and applicable documentation so new dispatch outcomes use `completed`, legacy `complete` remains valid, and older-reader limitations are clear; keep installed guidance aligned with its blueprints.
- [x] 4. Run the focused compatibility tests and applicable project quality gates; verify resolution counts and that retries do not redispatch or duplicate history.
