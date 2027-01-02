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
