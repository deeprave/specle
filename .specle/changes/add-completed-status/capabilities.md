# Capability proposal: Completed review-dispatch status

## Updated: Verification and review

Source: `requirements.md` and `acceptance.md` in this change; current capability `.specle/capability/review.md`.

### Requirement: Record settled review dispatches

Newly recorded finished review dispatches use `completed`. Existing `complete` dispatch values remain accepted with the same terminal meaning. This compatibility does not change the `complete` lifecycle status or pause-recovery state.

### Scenario: Reconcile legacy and current dispatches

- **WHEN** validation or review reconciliation reads settled dispatches using `complete`, `completed`, or both
- **THEN** it treats them identically without rewriting historical records or redispatching finished work
- **AND** unfinished or unknown states remain unsettled and older-reader limitations are documented

## Added

None.

## Deleted

None.

### Requirement: Record verification and review results

New verification and review results use `passed` or `failed` as applicable; readers preserve the meanings of legacy `pass` and `fail`. Both failure spellings retain existing verification safeguards, while `review-findings` and `findings` remain unchanged. Older installations may not recognise new result values.

- **WHEN** a result is recorded or read using a current or legacy spelling
- **THEN** equivalent values have the same validation, routing and reconciliation meaning without rewriting existing records
