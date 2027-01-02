# Estimate: Completed review-dispatch status

**Size:** S

**Breakdown:** Approximately 6–8 modified runtime, test, guidance and documentation files; four focused implementation tasks. No new runtime file is required. The principal risk is treating a distinct lifecycle or pause-recovery `complete` as a dispatch state, or treating an unfinished dispatch as settled.

**Confidence:** High. The contract is limited to review dispatches; the existing runtime checks are concentrated in change-record validation and lifecycle routing. Agent guidance owns dispatch writes.

**Recommendation:** Proceed directly to a small test-first task plan. Preserve legacy records and explicitly document that older installations may not understand newly written `completed` values.

**Similar past work:** `fix-approved-review-validation` corrected validation of approved records with outstanding review work.
