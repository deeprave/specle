# Estimate: terminology and file model

- **T-shirt size:** XL
- **Breakdown:** Approximately 5–10 new or moved managed artifacts, 70–120 modified files and 15–25 implementation tasks. A preliminary search found 69 files mentioning the current collection, commands or overview artifact; a complete audit will establish the actual scope.
- **Risks:** Consistent names across the CLI, schemas and installed guidance; safe version-1 classification and resumable migration; validation and temporary guidance retirement; locking and update gating; preservation of existing work and user-owned content.
- **Confidence:** Medium-low. The desired boundaries are decided, but the full inventory and migration interactions remain to be designed.
- **Recommendation:** Produce a detailed design before tasks. Keep the coordinated rename and migration together unless design identifies a genuinely independent boundary. Preserve other existing work without assuming dependencies.
- **Similar past work:** `rename-changes-to-specs` changed the vocabulary and collection; `support-control-plane` coordinated broad path and lifecycle changes; `retire-sidecar-skills` addressed managed skill retirement.
