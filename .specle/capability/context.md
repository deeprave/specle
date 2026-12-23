# Capability: Worktree hand-off context

## Purpose

Keep optional local hand-off information in the shared control directory, separate from authoritative lifecycle state.

## Requirement: Maintain shared hand-off context

### Scenario: Record a hand-off

- **WHEN** project policy enables context maintenance
- **THEN** agents can retain concise milestones, informal todos, directives and other context in the ignored shared control-directory `context.json`

### Scenario: Determine lifecycle state

- **WHEN** an agent needs authoritative status or delivery evidence
- **THEN** it reads the durable change record rather than treating hand-off context as authoritative

Milestones are retained as a concise recent history, not an unbounded log. Context is not a delivery artifact.

## Requirement: Maintain useful hand-off context

When context maintenance is enabled, agents maintain concise current hand-off information that helps a successor understand the relevant focus, decisions and rationale, open questions, blockers and next steps when useful. Preserve unrelated content and update or remove stale context; avoid duplicating authoritative records.

### Scenario: Hand off current work

- **WHEN** an agent has relevant current context to pass to another agent
- **THEN** it records useful, concise context subject to project permissions

## Requirement: Record evidenced lifecycle milestones

When context maintenance is enabled, agents record first activation, new delivery and archival outcomes from durable evidence. Remind the agent at transition boundaries and reconcile after the event occurs; repeated processing must not duplicate a retained milestone for the same event. Keep roughly 8–12 recent, relevant milestones without an exact limit, prune older entries, and maintain the existing permission rules.

### Scenario: First activation

- **WHEN** a change, sidecar or spike is first activated
- **THEN** record its activation once; unselected estimation and resumption do not constitute a new activation

### Scenario: New delivery

- **WHEN** approved work becomes committed with a new delivery
- **THEN** record the evidenced delivery, without duplicating it on retry or update

### Scenario: Archival

- **WHEN** work is archived with a terminal outcome
- **THEN** record one milestone reflecting the outcome and evidenced delivery state, without claiming that an open PR has merged

### Scenario: Optional context unavailable

- **WHEN** optional hand-off context cannot be maintained
- **THEN** report the maintenance issue without making context a lifecycle prerequisite or inventing an event

Sources: `restructure-spec-state`, `resurrect-context-json` and `fix-milestone-updates` in `.specle/archive/`.

### Scenario: Coordinate shared context

- **WHEN** sessions update hand-off context through a shared control directory
- **THEN** they lock, reread and update the shared document without discarding unrelated changes
