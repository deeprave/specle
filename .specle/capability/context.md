# Capability: Worktree hand-off context

## Purpose

Keep optional local hand-off information separate from authoritative lifecycle state.

## Requirement: Maintain context locally

### Scenario: Record a hand-off

- **WHEN** project policy enables context maintenance
- **THEN** agents can retain concise milestones, informal todos, directives and other context in the ignored worktree-local `.specle/context.json`

### Scenario: Determine lifecycle state

- **WHEN** an agent needs authoritative status or delivery evidence
- **THEN** it reads the durable spec record rather than treating hand-off context as authoritative

Milestones are retained as a concise recent history, not an unbounded log. Context is not a delivery artifact.

Sources: `restructure-spec-state` and `resurrect-context-json` in `.specle/archive/`.
