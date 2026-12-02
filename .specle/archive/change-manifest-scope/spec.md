# Remove the manifest command and maintained file

Remove the `specle manifest` CLI command and its CLI-specific dispatch, imports and help. Remove `src/specle/blueprints/manifest` and `docs/MANIFEST.md`. Update the local-only release skill to remove manifest generation, its output check and manifest-specific version restrictions while preserving PEP 440 validation and the other release safeguards.

The existing manifest-reading and fingerprinting code used by `specle update` remains until the separate `refactor-specle-update` change replaces that mechanism. With no maintained manifest, the existing reader yields an empty generation inventory, and update uses its existing comparison until version-based updates replace it. Upgrades and removals of managed skills do not require confirmation; unmanaged skill collisions still require confirmation. Preserve installation and other CLI behaviour.

Do not add tests whose purpose is to assert that removed or renamed items no longer exist; verify meaningful remaining CLI, release and update behaviour.

An unresolved preflight conflict blocks the entire update; the user resolves the conflict or explicitly authorises the override. Document that differing managed policies require confirmation while prior provenance is unavailable.
