# Estimate: Add completeless delivery support

- **T-shirt size:** XL
- **Breakdown:** 2 new skill artifacts (the installed and blueprint `archive` skill); approximately 30 modified skill, policy, onboarding, schema, CLI, runtime, documentation, and test files; approximately 32 implementation and regression tasks. Key risks are redefining committed without breaking correction routes or historic archives, separating merge/release, archive, and syncspecs responsibilities, maintaining latest-only capability reconciliation safely across reactivation cycles, and expressing the legacy preference without inferring it.
- **Confidence:** Medium
- **Recommendation:** Produce a technical design before task planning. Keep committed delivery, complete release/merge, explicit archive, capability reconciliation, and syncspecs delivery as separate owners, then test lifecycle transitions and inventory output alongside each delivery-model route. This is one coherent workflow migration rather than a candidate for splitting.
- **Similar past work:** `.specle/archive/cleanup-complete/` redesigned finalisation on the original PR; `.specle/archive/add-delivery-policy/` introduced delivery policy and completion workflow; `.specle/archive/link-sidecar-completion/` added joint-delivery archival; `.specle/archive/refactor-change-record/` centralised lifecycle-derived next actions.
