# Tasks

- [x] 1. Add behaviour-focused tests and CLI argument handling for mutually exclusive artifact choices, named capabilities and selected-spec defaults.
- [x] 2. Test and implement read-only resolution and display of each named or selected active/archived spec artifact and capability record, including missing, unreadable and duplicate cases.
- [x] 3. Test and implement faithful readable YAML status output using the existing schema and StrictYAML where suitable, explicitly preserving nulls, empty collections and extension values without adding PyYAML.
- [x] 4. Document the command and examples, then run project quality gates and verify all requested behaviours.
- [x] 5. Make existing artifacts in active and archived directories accessible when status is missing or invalid, report missing artifacts clearly, and detect duplicate directory names even when one status is invalid.
- [x] 6. Align status-display verification with the display-only requirement and rerun applicable quality checks.
