# Requirements: Allow define spike

## Introduction

A spike is a Specle spec, but its own skill currently combines initial definition with later investigation. This makes creation inconsistent with the common `define` workflow and blurs the activation hand-off.

## Requirements

### 1. Define spikes consistently

**User story:** As a developer, I want to define a spike for later work without starting the investigation or replacing an active selection.

1. `define` SHALL support creating an explicitly named `kind: spike` spec with `status: defined`.
2. Defining a spike SHALL record enough user-directed context to identify the investigation question, scope and research effort without commencing research.
3. Defining a spike SHALL NOT replace `.specle/current-change`, mark the spike `spiking` or `complete`, or perform implementation work.
4. Existing defined spike creation paths and lifecycle guidance SHALL be reconciled so there is one clear owner of definition.

### 2. Activate and conduct an existing spike

**User story:** As a developer, I want activation to conduct the spike I defined without recreating it.

1. Activating an eligible spike SHALL select the existing spec and invoke `spike` for that same record.
2. `spike` SHALL conduct a bounded read-only investigation, record evidence, recommendations and risks, and complete the existing record without creating a duplicate.
3. The spike SHALL preserve its ability to identify a resulting spec when one is created.
4. Lifecycle metadata, user-facing documentation and installed and blueprint skills SHALL agree on definition, activation, investigation and completion.

### 3. Reconsider the spike findings model

**User story:** As a developer, I want the spike’s initial definition and eventual findings represented clearly rather than assuming the existing `findings.json` structure is correct.

1. The change SHALL assess the current `findings.json` fields, consumers and lifecycle responsibilities and present a concrete recommendation for representing the definition and results.
2. Material changes to the artifact shape, schema or compatibility SHALL require user direction before implementation.
3. Existing API and schema versions SHALL NOT be bumped without explicit user authorisation and justification.
4. The chosen design SHALL preserve relevant investigation context and findings without claiming implementation delivery.

## Verification

Verify definition without activation, activation of an existing spike, research and completion without duplicate creation, and any user-approved artifact representation. Run the project quality gates. This work does not depend on any future unimplemented spec.
