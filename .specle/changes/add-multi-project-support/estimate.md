# Estimate

**Size:** XL

**Breakdown:** Approximately 2–4 new implementation and schema files and 20–35 modified implementation, skill, documentation and test files; roughly 10–15 top-level test-first tasks. The work covers durable project registration, shared connection and session integration, ownership resolution, project-filtered listing in multiple formats, lifecycle skills and cross-project definition, plus registered-project worktree discovery during shared rename. Counts are indicative, not a delivery deadline.

**Confidence:** Medium-low. Project identity, persistent checkout discovery and safe legacy reconciliation affect the storage and failure model; worktree availability and mixed legacy ownership need careful cross-platform verification. Skill-based lifecycle enforcement and the CLI must agree.

**Recommendation:** Design is required. Agree the durable identity and checkout registration model before implementation. Keep the requested scope coherent, but order it in independently testable slices and reassess whether to split delivery after the design exposes dependencies. Preserve existing saved work and single-project behaviour.

**Similar past work:** `examine-session-registry` established shared control, session associations, migration and shared rename safeguards; `support-control-plane`, `add-session-skill` and `add-spec-locking` established the supporting coordination. The new project registry is independent of session lifetime.
