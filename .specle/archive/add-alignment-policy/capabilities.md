# Proposed capability changes

## Updated: Spec lifecycle and planning

Update `Prepare a normal change`, including `Confirm planning before preparation` and `Confirm implementation`, to preserve explanation and the Build alignment summary while allowing explicitly configured decision-gated projects to independently waive the corresponding confirmations. Manual mode and missing, incomplete, conflicting or unrecognized policy retain existing stops.

### Scenario: Choose activation and Build alignment

- **WHEN** onboarding configures decision-gated progression
- **THEN** it collects and records independent post-activation, pre-build and pre-commit confirmation choices; the existing confirmations remain required by default

- **WHEN** an explicit complete policy disables the post-activation or pre-build confirmation
- **THEN** the relevant summary is still presented and the owning workflow continues without that confirmation

## Updated: Delivery

Update the review-to-commit hand-off to honor the independent pre-commit choice for decision-gated projects, while retaining every configured delivery-model prerequisite and external-write authorisation boundary.

### Scenario: Continue to commit

- **WHEN** review approves work and a complete decision-gated policy disables pre-commit confirmation
- **THEN** the workflow continues to `commit`, which still requests any required authorisation for external delivery

## Updated: Project onboarding and automation guidance

Describe the three independent choices in the project automation policy. Manual mode and absent, incomplete, conflicting or unrecognized guidance preserve the existing stops. Material decisions, failed verification, triage and external-delivery authorisation remain unchanged.
