---
name: target
description: Resolve a named or selected Specle target.
usage: Use when a skill locates a target using a name or the worktree selection.
specle_managed: true
specle_version: "1.1.0"
---

# Target

1. Use the `control-directory` workflow and the calling skill's rules for explicit names, default selection, accepted kinds, lifecycle states and active or archived locations.

Use the `change-names` workflow when locating or enumerating change records.
2. If a name was supplied, locate that exact record in permitted collections; otherwise read the worktree-local current-change selector if the caller permits a selected default. Read the target's status and relevant artifacts from the resolved shared path.
3. Apply the caller's eligibility checks and report missing, ambiguous or ineligible targets. Do not implicitly select, replace, create or mutate a target. Before any later mutation, apply the reservation workflow's project ownership check to the target and each related record that will be changed. Use the `operation-locks` workflow and reread protected state.
