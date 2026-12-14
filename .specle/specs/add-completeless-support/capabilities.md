# Proposed capability changes: Add completeless delivery support

## Added

None.

## Modified

### workflow

**Requirement: Keep committed work resumable**

A successful implementation delivery remains active at `committed`. Commit records implementation evidence but does not request auto-merge. A committed record may return through review and corrective delivery without a duplicate spec.

**Scenario: Complete work for now**

- **WHEN** a committed selected spec is completed
- **THEN** Specle checks its recorded request, releases that selection safely to the configured default branch, and retains the committed record unless explicit archive routing occurs

**Scenario: Reopen submitted work**

- **WHEN** an explicitly named committed record has an open recorded request
- **THEN** activation may safely restore its recorded branch for triage or additional work

Source: Requirements 1 and 2; Design overview.

### delivery

**Requirement: Reconcile merge effects deliberately**

After confirmed request merge, complete applies the current capability proposal and removes fulfilled dependencies. It requests permission before merging an eligible request and never requests auto-merge.

**Requirement: Archive separately**

Archive accepts only non-current committed records. An open request stops without mutation; a closed unmerged request uses confirmed cancellation; a merged request becomes local terminal archive history. Syncspecs remains the sole delivery workflow for inventory changes.

Source: Requirements 2 and 4; Design architecture and error handling.

### inventory

**Requirement: Show committed actionability**

Inventory retains active committed records. The selected committed record reports `complete`; a non-current committed record reports `archive` in text, JSON, CSV, and Markdown.

**Scenario: List submitted work**

- **WHEN** `specle specs` renders an active non-current committed record
- **THEN** it displays status `committed` and next action `archive`

Source: Requirement 5; Design report/output rendering.

### sidecars

**Requirement: Retain jointly delivered evidence**

Jointly delivered sidecars retain matching committed delivery evidence through completion, correction, cancellation, and archive decisions. They are not archived merely because their parent is committed.

Source: Requirement 1; Design architecture.

### project-quality

**Requirement: Track capability merge state and migration choice**

Each spec records only its latest successful capability reconciliation and exposes an at-a-glance status summary showing whether the current proposal is applied. Onboarding explains committed-for-now as the breaking default and records any legacy automatic-archive opt-in.

Source: Requirements 3 and 6; Design API/data.

## Deleted

None.
