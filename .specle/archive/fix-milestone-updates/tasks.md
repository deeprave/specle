# Tasks: Transition-driven milestones and useful handoff

- [x] 1. Examine the status and delivery schemas and each transition path to establish evidence and stable identities for first activation, new delivery and terminal archival, including retries, sidecars and spikes. Record any genuine ambiguity before changing policy. Files: `src/specle/schemas/`, `src/specle/blueprints/skills/`, `design.md`.
- [x] 2. Update the portable context policy to explain useful current handoff context, event-driven milestones, evidence, retained-entry deduplication, recovery and failure handling while preserving existing permissions and unrelated data. File: `src/specle/blueprints/policies/context.md`.
- [x] 3. Add concise context reminders immediately before applicable lifecycle transitions and post-event reconciliation instructions, covering normal and abbreviated activation, direct sidecar execution, delivery, completion and cancellation, including retries and joint deliveries. Files: affected `src/specle/blueprints/skills/*/SKILL.md`.
- [x] 4. Update installed managed policy and skill copies consistently, respecting existing local edits and the repository's blueprint version rules; update applicable user-facing documentation if needed. Files: affected `.agents/policies/`, `.agents/skills/` and documentation.
- [x] 5. Exercise representative agent handoff and retry scenarios using existing capabilities and inspect all affected transition paths; check disabled or malformed context, evidence, retention, cancellation, and pending PR delivery. Do not create workflow tests or prose-matching tests. Run existing project quality gates and Specle validation.

- [x] 6. Restore managed-document versions to their original release values, as explicitly directed; release preparation owns future version updates.
- [x] 7. Reword retention across the policy and planning artifacts to target roughly 8–12 recent milestones without a strict limit.
