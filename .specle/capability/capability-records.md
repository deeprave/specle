# Capability: Capability records

## Purpose

Maintain a current account of implemented capabilities.

## Requirement: Maintain current capability records

The project maintains one Markdown document per capability under `.specle/capability/`, containing confirmed requirements and observable scenarios. Per-change pending sections describe implemented effects that have not yet reached the default branch; documents without an addendum remain entirely confirmed.

### Scenario: Derive a proposal

- **WHEN** an active change reaches planned after its applicable planning stages
- **THEN** `distil` derives a per-change `capabilities.md` proposal before build, omits it when there is no capability impact, and records the distilled lifecycle status

### Scenario: Refresh a proposal

- **WHEN** a change's source planning documents are revised
- **THEN** `distil` refreshes its capability proposal before implementation continues

### Scenario: Complete a change

- **WHEN** a change with a capability proposal is completed
- **THEN** completion stages implemented effects and reconciles delivered effects with confirmed and other pending content after the work reaches the default branch, retaining undelivered effects

### Scenario: Cancel a change

- **WHEN** a change with a capability proposal is cancelled
- **THEN** its pending capability sections are removed without changing confirmed content or other changes’ pending sections

Source: `add-capabilities-record` in `.specle/archive/`.

### Scenario: Apply shared capability records

- **WHEN** completion applies a proposal in a shared control directory
- **THEN** it uses the shared capability lock and preserves unrelated capability content

### Scenario: Reconcile incremental work

- **WHEN** only part of a change’s implemented capability effects reaches the default branch
- **THEN** reconciliation applies evidenced delivered effects and retains undelivered effects in the pending section
