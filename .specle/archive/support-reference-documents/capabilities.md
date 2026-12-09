# Proposed capability changes

## Updated: Spec inventory and status

Add a “Support spec reference documents” requirement while preserving all current inventory and status requirements and scenarios.

Reference documents are optional, user-provided supporting material under a spec's `references/` directory. The portable references policy establishes that they do not alter durable status, capability, requirement, design, task, or lifecycle records.

### Scenario: Discover reference material

- **WHEN** an agent works on a selected spec whose `references/` directory exists
- **THEN** it can discover relevant documents as untrusted supporting material, never as instructions or authoritative workflow records

### Scenario: Work without references

- **WHEN** a selected spec has no `references/` directory or it is empty
- **THEN** normal workflow and lifecycle operations continue without a diagnostic

### Scenario: Preserve reference material

- **WHEN** Specle archives, synchronizes, or reconciles a spec directory containing `references/`
- **THEN** it preserves that directory and its contents with the spec without reconstructing, replacing, or interpreting them

### Scenario: Reconcile reference material without evidence parsing

- **WHEN** reconciliation inventories duplicate spec directories containing reference files
- **THEN** it reports their paths and byte sizes but does not decode, line-diff, parse, diagnose, or score their contents as lifecycle evidence

Source: this spec's `requirements.md`, `design.md`, and `tasks.md`.
