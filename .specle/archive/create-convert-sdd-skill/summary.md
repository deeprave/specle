# Summary: Create an SDD conversion skill

## Summary

Specle now provides a managed `convert-sdd <sdd>` skill for user-approved conversion from supported or unknown specification-driven development systems.

## Outcome

The skill ships offline mappings for seven common systems, investigates unknown systems from local and user-provided evidence, and maps source material into flat Specle records without creating a hybrid specification workflow.

## What changed

Added the managed source and installed skill, registered it in the packaged inventory, and added contract coverage. The conversion guidance distinguishes unfinished source work from completed or task-complete capability evidence, preserves source-reported progress, and creates or safely appends approved destinations.

## Key decisions and limits

Conversion remains user-directed and local. It does not add transactional publication, source-snapshot concurrency handling, control-plane routing, hierarchy migration, or universal secret-scanning policy.
