# Summary: Improve spec and capability commands

## Summary

Specle now clearly separates inspection of spec records from browsing capability records. `specle spec` presents current work or a named spec artifact, while `specle capability` provides deterministic capability discovery and display.

## Outcome

Users can inspect the selected spec and registered sidecars without changing local state, view a named spec's `spec.md`, list the readable artifacts available for a spec, and receive contextual errors when an artifact is absent. Capability browsing is available through its dedicated command.

## What changed

- Added shared optional-spec resolution for commands that accept a spec name.
- Added `specle capability [name]` and clarified `specle spec` output and artifact options.
- Documented the distinction between proposed capability deltas and the current capability ledger.
- Established that design test strategies cover supported replacement behaviour rather than proving removed interfaces are absent.

## Key decisions and limits

The capability proposal for this change is applied to the current ledger during finalisation, preserving the ledger as the durable record of active behaviour.
