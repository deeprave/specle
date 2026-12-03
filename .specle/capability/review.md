# Capability: Verification and review

## Purpose

Check completed implementation work and capture decisions on review feedback.

## Requirement: Verify and review

### Scenario: Verify implementation

- **WHEN** implementation tasks are complete
- **THEN** verification checks the work against its spec and required project quality gates

### Scenario: Review verified work

- **WHEN** verification passes
- **THEN** an independent reviewer assesses the implementation and records approval or findings

## Requirement: Triage feedback

### Scenario: Resolve review decisions

- **WHEN** the user has decided all review findings
- **THEN** resolve routes accepted work and preserves decisions and outcomes in the review record

### Scenario: Close pull-request review threads

- **WHEN** triage targets a pull request
- **THEN** resolve responds to and closes decided threads after triage, using the final decisions

The review-findings JSON contract can retain sources, decisions, dispatch outcomes and resolution summaries. Structured elicitation may be used where supported, with conversational fallback.

Sources: `add-specle-validate`, `fix-approved-review-validation`, `enhance-triage-findings`, and `add-triage-elicitation` in `.specle/archive/`.
