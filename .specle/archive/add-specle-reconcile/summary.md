# Summary: Reconcile duplicate spec records

## Summary

Specle can identify conflicting spec records, compare their artifacts and guide users through explicit reconciliation.

## Outcome

Users can diagnose duplicate and invalid spec names, inspect a concise comparison and choose how to retain, rename or repair records.

## What changed

Reconciliation weighs lifecycle, review and artifact evidence, reports uncertainty and preserves ambiguous references. Spec naming rules and inventory reporting were updated, and the session registry command is now `specle session`.

## Key decisions and limits

Reconciliation recommends actions without choosing them for the user. Invalid and partially usable records remain discoverable for repair.
