# Requirements: Durable transition milestones

## Transition-driven updates

1. When handover maintenance is enabled, the system SHALL record a milestone for a spec’s first activation, using the durable first-activation record to distinguish it from subsequent resumes. This applies to normal changes, sidecars and spikes. Estimating an unselected normal change SHALL NOT itself produce an activation milestone.
2. When a spec transitions from approved to committed and a new delivery is established, the system SHALL record a delivery milestone tied to that delivery. Retrying or updating the same delivery SHALL NOT create a duplicate new-delivery milestone.
3. When a committed spec is archived as complete, the system SHALL record one milestone for archive finalisation that reflects the evidenced delivery state. It SHALL NOT describe delivery as complete when the configured final delivery event, such as merging an open pull request, has not occurred.
4. When a spec is archived from any other eligible state, the system SHALL record one milestone reflecting the actual archival outcome, including cancellation. A single archive event SHALL NOT produce multiple milestones merely because it matches more than one rule.
5. These milestones SHALL be based on durable transitions and actual archive events, independently of which skill initiates them. Invoking or retrying a skill without the corresponding event SHALL NOT create a milestone.

## Handover integrity

6. Milestone updates SHALL be idempotent for the same spec and event, including retries and recovery from partial work. Distinct new deliveries SHALL remain distinguishable.
7. Updates SHALL respect project context-maintenance and reviewer permissions, preserve existing unrelated handover content, and keep the handover optional, ignored, worktree-local and non-authoritative.
8. Milestones SHALL describe only outcomes supported by durable state and delivery evidence. They SHALL NOT invent prior transitions or imply verification, delivery or completion that has not occurred.
9. The handover SHALL retain a concise recent milestone history, normally roughly 8–12 entries, and prune older entries to prevent unbounded growth without enforcing an exact limit.
10. The context policy SHALL explain that the handover provides actionable context for a new agent, beyond a history of milestones. It SHALL guide agents to capture and maintain relevant current focus, decisions and rationale, unresolved questions or blockers, and useful next steps when applicable.
11. Handover guidance SHALL encourage concise, current information that complements durable specs and project guidance, removing or updating stale context rather than duplicating authoritative records or requiring irrelevant entries.

## Design considerations

Identify the durable event boundaries, delivery identity and retry semantics for each applicable change kind and delivery model. Consider partial failures between durable state and optional handover maintenance without making context a prerequisite for lifecycle work.
