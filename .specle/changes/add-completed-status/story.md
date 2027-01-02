# Make completed the review-dispatch status

Review follow-up records currently use `complete` for a finished dispatch, while normal prose and the resolution-history counter use `completed`. In recent work, `completed` was recorded for finished dispatches and `specle validate` rejected the otherwise settled review because the runtime checks only `complete`. Correcting the records required an avoidable manual repair.

Make `completed` the canonical adjective describing a finished review-dispatch state. Existing `complete` values remain valid aliases with the same meaning, so older records continue to validate and workflows can resume without redispatching completed work. Newly recorded finished dispatches use `completed`. The `complete` skill is correctly named as an action and is not being renamed. Align the relevant runtime readers, validation, review and resolve guidance, schemas where applicable, and tests with this contract.

This change is limited to review-dispatch state. It does not rename the `complete` change lifecycle status, the `complete` skill or command, or the pause-recovery state. It does not rewrite historical records as a prerequisite. `refactor-specle-validate` concerns the structure and reach of validation; this change concerns the compatibility and meaning of one review-dispatch value and does not depend on that refactor.

Verification should exercise both spellings in active and archived review records, approved resolved-review validation, follow-up reconciliation and retry, new writes and resolution counts, and rejection of unfinished or unknown dispatch states. Check mixed-version deployment implications and document any compatibility limits without claiming older installations understand a newly written value.

Verification and review result values also use `passed` and `failed` for new records, with legacy `pass` and `fail` accepted as equivalent aliases. Preserve the meanings of the findings statuses and avoid rewriting existing records.
