# Tasks

- [x] 1. Add behavior tests and implement case-insensitive identity and status-led artifact comparison, including complete, cancelled, conflicting and uncertain cases.
- [x] 2. Add behavior tests and expose read-only machine-readable analysis and candidate remedies through `specle reconcile`.
- [x] 3. Add behavior tests and implement user-directed archive-winner recovery, including selected active-only artifact copying without overwriting archive contents.
- [x] 4. Add behavior tests and implement user-directed live-spec rename, reference updates and recoverable failure handling.
- [x] 5. Update `specle specs` and the specs skill to report each case-insensitive duplicate once with display status `duplicate`, copy diagnostics and next `reconcile`, across supported formats.
- [x] 6. Document reconciliation, verify cache freshness and validation after recovery, and run project quality gates.
- [x] 7. Unify case-insensitive direct and inventory identity lookup and detect duplicates independently of status parsing.
- [x] 8. Refine chronology and corrupted-evidence reporting and recovery in accordance with the accepted decisions.
- [x] 9. Report active-only collisions and support explicit selection and rename with identifiable reference updates.
- [x] 10. Verify the revised behavior and run project quality gates.
- [x] 11. Update exactly matching references when renaming a selected active copy, preserve and report ambiguous references, and verify the behaviour.
- [x] 12. Discount and report invalid creation timestamps in identity comparisons.
- [x] 13. Provide a selected-copy read-only preview of reference updates and ambiguous references; verify the revised behaviour and project quality gates.
- [x] 14. Evaluate creation-date conflicts independently of kind and handle oversized timestamps as unavailable; verify the behaviour and project quality gates.
- [x] 15. Handle integer digit-limit parsing failures in comparison and reference inspection; verify the behaviour and project quality gates.
- [x] 16. Treat integer digit-limit failures as malformed status during inventory discovery and validation; verify the behaviour and project quality gates.

Tasks 1–16 record the prior implementation and review history. Their interface decisions involving copy/discard, active-copy and rename-preview options have been superseded by the revised design.

- [x] 17. Implement collision and invalid-uppercase discovery, `reconcile list` and concise `diagnose [<name>]`, including evidence, findings comparisons and recommended actions.
- [x] 18. Implement non-interactive keep, rename and inferred status-repair actions, with clear consequences and recoverable operations; remove superseded options.
- [x] 19. Enforce lowercase filesystem-safe spec names in central validation, creation and rename workflows; update relevant skills, policies and documentation while allowing discovery and repair of existing uppercase names.
- [x] 20. Verify the revised user-facing workflow, evidence, recovery and naming rules, and run the project quality gates.
- [x] 21. Order duplicate removal and name repair correctly, preserve ambiguous live references, and support standalone `--repair-name` for active and archived specs.
- [x] 22. Report one-sided findings and changed entries under shared IDs, verify the revised behaviour and run project quality gates.
- [x] 23. Attribute references during distinct active/archive rename: update active selectors and reciprocal links, preserve and report ambiguous references, and verify the behaviour and project quality gates.
- [x] 24. Reuse reference attribution for uncertain and distinct active/archive renames, validate reciprocal relationships using lifecycle checks where possible, and verify the behaviour and project quality gates.
- [x] 25. Preserve and report matching links when archive relationship evidence is unavailable; verify the behaviour and project quality gates.
- [x] 26. Apply attribution to every active/archive rename and treat unusable archived relationship entries as ambiguous while respecting optional fields; verify behaviour and project quality gates.
- [x] 27. Handle listed collisions involving multiple active or archived copies, or give an actionable refusal without guessing; verify the behaviour and project quality gates.
- [x] 28. Require an explicit exact active name for a multiple-active rename and verify the behaviour and project quality gates.
- [x] 29. Implement deterministic evidence-weighted diagnosis with identity checked first, concise recommendations and reasons, uncertainty handling and unique-file warnings.
- [x] 30. Unify applicable status and name repairs under `--repair`, preserving duplicate resolution ordering and reporting individual outcomes.
- [x] 31. Correct installed and packaged lifecycle guidance to use `specle reconcile diagnose <name>`; update other affected guidance and verify the revised behaviour and project quality gates.
- [x] 32. Apply the requested evidence-weight hierarchy to relevant artifact and findings differences, without inferring chronology from file size or count alone.
- [x] 33. Report unique files removed by the selected keep action, including an alternative to the recommendation; verify behaviour and project quality gates.
- [x] 34. Include usable progress, verification, review and delivery status evidence at the strongest weight; account for structural changes in shared findings and planning artifacts without guessing their direction, and verify behaviour and quality gates.
- [x] 35. Include usable nested completion delivery evidence without inferring a winner solely from failures or review findings; verify behaviour and quality gates.
- [x] 36. List readable uppercase records as specs without case folding or naming validation, with status `invalid`, a reconciliation diagnostic and next action; align the specs skill.
- [x] 37. Discover existing names in reconciliation without name-rule filtering, flag invalid names and support appropriate repair, including lowercase transformations that remain invalid; verify behaviour and quality gates.
- [x] 38. Scan every active spec directory when updating references during name repair, update identifiable references in readable records and report ambiguity; verify with behaviour-focused tests.
- [x] 39. Detect case-insensitive duplicate names during validation even when names are invalid, and verify duplicate takes precedence over invalid in listings.
- [x] 40. Ignore invalid relationship kinds during attribution, retain and report ambiguous links, and preserve the original kind value for display.
- [x] 41. Display labelled artifact comparison summaries with identical, added/removed counts and missing-side outcomes, ordered by evidence score; break equal scores in favour of the archive without overriding conflicting evidence, and verify behaviours and project checks.
- [x] 42. Reduce update timestamps to light evidence; compare review history and valid decisions for evidence of subsequent revision without treating finding counts or unsupported ordering as progression; verify behaviour and project checks.
