# Summary: Align change terminology and migration

## Summary

Specle now uses change terminology consistently across its workflow, commands and records, with an agent-led migration for existing version 1 installations.

## Outcome

Projects can describe primary work as features, tooling or chores and migrate existing records while preserving their identities and applicable lifecycle history.

## What changed

The active collection is `changes`, its overview artifact is `story.md`, and the matching inventory and record commands are `list` and `change`. The conversion, pause and synchronisation skills use the shorter names `convert`, `pause` and `sync`. New changes with requirements include acceptance scenarios that verification checks against evidence.

The update workflow detects version 1 records and installs temporary migration guidance. An agent converts records incrementally, and validation retires the guidance when migration is complete. Updates preserve unrelated project-owned content and refuse to run while a change or sidecar is active.

## Key decisions and limits

The migration replaces the former interfaces rather than retaining permanent compatibility aliases. Existing changes without acceptance scenarios keep their existing verification contract.
