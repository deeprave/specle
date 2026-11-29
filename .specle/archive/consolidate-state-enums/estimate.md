# Estimate: Consolidate state enums

- **T-shirt size:** L
- **Breakdown:** Approximately one new enum module and schema version, changes across state readers, lifecycle, inventory, distribution and documentation, and six implementation tasks.
- **Key risks:** Compatibility of versioned schema consumers and immutable archives; keeping the enum aligned with packaged skills without rejecting unrelated user skills; avoiding duplicated sources of truth.
- **Confidence:** Medium.
- **Recommendation:** Design compatibility and inventory ownership explicitly. The three enums form one coherent change; no dependency on queued work is assumed.
- **Similar past work:** `versioned-json-schemas`, `add-specle-changes-index`, and `allow-sidecar-activation` established schema, listing and lifecycle behaviour.
