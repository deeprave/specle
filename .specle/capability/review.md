# Capability: Verification and review

## Purpose

Check completed implementation work and capture decisions on review feedback.

## Requirement: Verify and review

### Scenario: Verify implementation

- **WHEN** implementation tasks are complete
- **THEN** verification checks the work against its change and required project quality gates

### Scenario: Review verified work

- **WHEN** verification passes
- **THEN** an independent reviewer assesses the implementation and records approval or findings

## Requirement: Triage feedback

### Scenario: Continue after all findings are declined

- **WHEN** every finding from implementation review or committed delivery is declined, tasks are complete, and no follow-up or review-response action remains
- **THEN** triage records decisions and their summary and proceeds directly to verification without a separate resolve step

### Scenario: Resolve review decisions

- **WHEN** the user has decided all review findings
- **THEN** resolve routes accepted work and preserves decisions and outcomes in the review record

### Scenario: Handle change-request feedback

- **WHEN** triage targets a change request and all required decisions have been recorded
- **THEN** resolve responds and resolves threads according to project-configured timing and choices, preserving pending actions for safe retry after follow-up work

### Scenario: Reconcile pending review actions

- **WHEN** follow-up work is ready and change-request review actions remain pending
- **THEN** outstanding review follow-up routes to `resolve` before `commit`, including incomplete accepted dispatches without pending replies; configured response timing remains in effect

The review-findings JSON contract can retain sources, decisions, dispatch outcomes and resolution summaries. Structured elicitation may be used where supported, with conversational fallback.

Sources: `add-specle-validate`, `fix-approved-review-validation`, `enhance-triage-findings`, and `add-triage-elicitation` in `.specle/archive/`.

### Scenario: Verify acceptance scenarios

- **WHEN** a change includes `acceptance.md`
- **THEN** verification assesses every Given, When and Then scenario against evidence and checks it only when satisfied
- **AND** verification passes only when every scenario is checked; existing changes without the artifact retain their established verification contract

## Requirement: Conduct independent agent reviews

### Scenario: Review with configured agents

- **WHEN** a user requests independent review of a supported target
- **THEN** configured available clients review independently, provide versioned evidence-backed findings and hand a same-target collation to user-led triage
- **AND** uncommitted and worktree reviews identify the reviewed snapshot with a fingerprint, and failed or invalid reviews are reported separately

### Scenario: Triage at an earlier decision point

- **WHEN** findings arise during planning, investigation or Build
- **THEN** triage preserves the applicable lifecycle stage and resumes the interrupted decision point when no action remains
- **AND** collation preserves canonical triage decisions without recording their rationale

### Scenario: Review an arbitrary subject

- **WHEN** a user requests independent review of a document, plan, repository or other identifiable subject
- **THEN** reviewers assess the requested scope with available evidence, and standalone findings retain recommendations and decisions without an unrelated change association
- **AND** Git comparisons, including those in another repository, retain their relevant revision and snapshot evidence

### Scenario: Follow up before final closure

- **WHEN** triage is invoked on an active completed branch-and-PR change without `.completed.json`
- **THEN** follow-up may proceed on a separate delivery and PR regardless of the original PR state
- **AND** when `.completed.json` exists, activation stops because the change is finally closed

## Pending changes

### add-completed-status

Review readiness and resolved-review validation treat `complete` and `completed` dispatch states identically as settled; other completion states are unchanged. Resolve guidance writes new completed dispatch outcomes as `completed`, preserves historical `complete` values, counts either spelling once and does not redispatch finished work. Older installations may not recognise newly written `completed` dispatches. Verification and review result guidance writes `passed` and `failed` where applicable; lifecycle validation and reconciliation accept legacy `pass` and `fail` with the same meaning. Older installations may not recognise the new result values.
