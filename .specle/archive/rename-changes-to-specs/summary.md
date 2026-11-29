# Summary: Rename changes to specs

Specle uses spec as the umbrella term for managed work, with change, bugfix, refactor and spike as kinds. Active records live in `.specle/specs`, and the listing command and skill are named `specs`.

The Specle checkout was migrated while retaining active records and lifecycle state. Guidance, the CLI, inventory and PR validation use the new terminology. The obsolete `prepare` skill was removed; `define` creates unstarted bugfix and refactor specs for later activation.
