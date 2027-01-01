# Estimate

**Size:** L

**Breakdown:** The scope spans the session registry, CLI, change status schema, shared installation and update, client guidance, cross-platform links and verification. The final file count depends on the guidance audit. Some implementation changes were made during the preceding discussion and need reconciliation against the revised requirements.

**Confidence:** Medium. Windows UAC integration, native discovery, resumable cross-filesystem migration and recoverable final connection need verification. The separate project registry remains future work.

**Recommendation:** Retain the existing shared registry lock and flat layout. Implement shared initialisation, local-to-shared record transfer and rename within this change; keep general multi-project operation and epics outside it. Preserve the local working set until verified cutover and coordinate any future project registration at that boundary.

**Similar past work:** `support-control-plane`, `add-session-skill` and `add-spec-locking` established shared paths, session associations and coordination.
