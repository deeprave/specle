# Requirements: completed review-dispatch status

## State and compatibility

1. A finished review follow-up dispatch SHALL use `completed` as its canonical persisted `dispatch.state` value for newly recorded outcomes.
2. Existing `dispatch.state: "complete"` SHALL remain a supported backwards-compatible alias for `completed`. Readers SHALL give the two values identical terminal meaning for accepted and varied findings without requiring migration or rewriting historical records.
3. Review validation, lifecycle decisions, triage, resolve and reconciliation SHALL interpret both spellings consistently, including mixed records, retries, completion counts and restoration of approved status. A completed dispatch SHALL NOT be dispatched again merely because it uses either spelling.
4. Pending, failed, malformed and unknown dispatch states SHALL retain their existing non-terminal or diagnostic behavior; accepting the alias SHALL NOT make unresolved work appear settled or bypass review, delivery or validation safeguards.
5. Changes to `review-findings.json` SHALL preserve source history, decisions, unrelated fields and historical records. Resolution-history `counts.completed` retains its existing meaning and spelling.
6. Managed review and resolve guidance, schemas where applicable, and user-facing documentation SHALL describe the canonical value and legacy alias consistently. The implementation SHALL identify and document any mixed-version limitation for older installations that cannot read newly written `completed` states; it SHALL NOT silently claim forward compatibility.

## Boundaries and verification

7. The `complete` change lifecycle state, the `complete` skill or command, and pause-recovery states SHALL remain unchanged by this work. No bulk rewrite of archived or active records SHALL be required.
8. Verification SHALL cover canonical and alias values individually and together, active and archived records, settled and unsettled findings, approved resolved-review validation, reconciliation and retry without duplicate dispatch or history, new writes, resolution counts and unsupported states. Run applicable project quality gates.

## Verification and review result compatibility

9. Newly recorded verification and review results SHALL use `passed` and `failed` where applicable. Historical `pass` and `fail` values SHALL remain valid aliases with identical meaning for lifecycle routing, validation and reconciliation, without rewriting historical records.
10. A failed result, whether `fail` or `failed`, SHALL never be treated as passing or permit a verification hand-off that existing safeguards would reject. Other review and lifecycle statuses, including `review-findings` and `findings`, remain unchanged.
11. Managed guidance and user documentation SHALL explain canonical results, legacy aliases and the fact that older installations may not understand newly written values.
