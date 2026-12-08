# Proposed capability changes

## Updated: Worktree hand-off context

Source: `.specle/capability/context.md`; preserve the existing requirement that context is optional, local, ignored and separate from authoritative lifecycle and delivery records.

### Requirement: Maintain useful handoff context

When context maintenance is enabled, agents maintain concise current handoff information that helps a successor understand the relevant focus, decisions and rationale, open questions, blockers and next steps when useful. Preserve unrelated content and update or remove stale context; avoid duplicating authoritative records.

#### Scenario: Hand off current work

- **WHEN** an agent has relevant current context to pass to another agent
- **THEN** it records useful, concise context subject to project permissions

### Requirement: Record evidenced lifecycle milestones

When context maintenance is enabled, agents record first activation, new delivery, and archival outcomes from durable evidence. Remind the agent at transition boundaries and reconcile after the event occurs; repeated processing must not duplicate a retained milestone for the same event. Keep roughly 8–12 recent, relevant milestones without an exact limit, prune older entries, and maintain the existing permission rules.

#### Scenario: First activation

- **WHEN** a change, sidecar or spike is first activated
- **THEN** record its activation once; unselected estimation and resumption do not constitute a new activation

#### Scenario: New delivery

- **WHEN** approved work becomes committed with a new delivery
- **THEN** record the evidenced delivery, without duplicating it on retry or update

#### Scenario: Archival

- **WHEN** work is archived with a terminal outcome
- **THEN** record one milestone reflecting the outcome and evidenced delivery state, without claiming that an open PR has merged

#### Scenario: Optional context unavailable

- **WHEN** optional handoff context cannot be maintained
- **THEN** report the maintenance issue without making context a lifecycle prerequisite or inventing an event
