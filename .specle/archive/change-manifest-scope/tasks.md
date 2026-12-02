# Tasks

- [x] 1. Remove the manifest subcommand and its CLI dispatch while preserving the remaining CLI and existing update path.
- [x] 2. Remove the maintained blueprint manifest and its dedicated documentation; retain update support for the absent-manifest path.
- [x] 3. Update the local release skill to remove manifest generation, its output check and manifest-specific version restrictions while preserving other release safeguards.
- [x] 4. Remove obsolete manifest CLI tests and preserve meaningful coverage of remaining CLI, installation, update and release behaviour.
- [x] 5. Allow managed skill upgrades and retired-skill removal without confirmation, preserving unmanaged conflict confirmation.
- [x] 6. Clarify that differing managed policies require confirmation while prior provenance is unavailable.
- [x] 7. Verify an unresolved preflight conflict blocks the entire update, and use async filesystem operations for the new test setup and assertions where straightforward.
