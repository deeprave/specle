# Summary: Consolidate Specle state enums

## Summary

Specle now uses central string enums for change kinds, lifecycle statuses and managed skill names, keeping validation and reporting consistent.

## Outcome

Unsupported change kinds and statuses are identified consistently, while supported records retain their existing string representation and schema identifier.

## What changed

The enums provide non-raising string conversion and shared classifications for lifecycle checks. The change-status 1.0 schema lists supported values, and packaged skill inventory checks detect mismatches with the managed-skill enum. Skill metadata, lifecycle handling and reporting use the shared definitions.

## Key decisions and limits

The existing schema version remains unchanged. Current skill names, unrelated user skills and delivery-event values are preserved.
