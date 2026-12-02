# Summary: Retire release manifests

## Summary

Specle no longer generates or maintains release manifests. Managed skill upgrades and retirement proceed without confirmation, while unmanaged skill collisions still require it.

## Outcome

Release preparation no longer depends on the manifest command. Updates continue to work without a maintained manifest.

## What changed

The manifest command, maintained manifest and dedicated documentation were removed, and the release workflow was updated. Update guidance explains that differing managed policies require confirmation while prior provenance is unavailable. An unresolved conflict blocks the entire update until resolved or explicitly overridden.

## Key decisions and limits

Per-skill version-based update decisions are planned separately. Until then, the existing inventory comparison remains in use.
