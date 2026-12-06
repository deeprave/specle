# Estimate: Add Specle reconcile

## T-shirt size

L

## Breakdown

Add a read-only duplicate analysis and explicitly selected recovery operation to the CLI, using existing SpecRecord location and validation behavior. Expect one or two new modules, CLI integration, documentation and outcome-focused tests across approximately six tasks. The main complexities are comparison of complete artifact trees, local Git history, preserving the chosen record and recovery after an interrupted operation.

## Confidence

Medium: duplicate detection exists, but reporting, comparison and the recovery interface need design and verification.

## Recommendation

Design the report and recovery flow before implementation. Keep diagnostics read-only by default and support removal only for exact copies, as requested in the spec.

## Similar past work

The archived `refactor-change-record` and `add-specle-artifacts` changes centralised SpecRecord and duplicate-location handling.
