---
name: capability-snapshot
description: Snapshot and revalidate shared capability records.
usage: Use when a skill compares or plans changes to shared capabilities.
specle_managed: true
specle_version: "1.1.0"
---

# Capability snapshot

1. Identify the relevant shared capability records and use the `operation-locks` workflow with `--capability` and any other resources required by the calling skill. Reread the protected records and capture the evidence needed for the caller's task.
2. Release locks before analysis, conflict discussion, user decisions, long work or another skill. Preserve the distinction between planning a proposal and applying it: planning does not modify authoritative capabilities.
3. Before a later bounded update, reacquire the complete lock set, reread and revalidate the current records and proposal. If they changed, reconsider the intended operation and seek any required decision without holding locks; preserve the calling skill's delivery and failure rules.

When reading a capability, treat content before `## Pending changes` as confirmed and each change-specific section after it as implemented but pending delivery. Existing documents without an addendum are entirely confirmed. Consider pending sections as context without presenting them as delivered behaviour.
