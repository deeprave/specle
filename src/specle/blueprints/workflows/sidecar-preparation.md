---
name: sidecar-preparation
description: Prepare an existing sidecar for its calling skill.
usage: Use when activation or distillation prepares an existing bugfix or refactor.
specle_managed: true
specle_version: "1.1.0"
---

# Sidecar preparation

1. Read the named item's status and existing artifacts. Apply the kind-specific definition and initial task-plan contract in `define`; complete only missing or incomplete prerequisites, preserving existing work. Revisit completed preparation when its story or design has changed.
2. Do not create another record, select a change, alter delivery relationships, invoke `build`, or execute tasks in preparation-only mode. Report an actionable failure if prerequisites cannot be established.
3. Return the preparation result to the calling skill; it owns continuation. Preserve bugfix reproduction and regression evidence or refactor invariants and baseline evidence, as applicable. Definition and preparation do not establish relationships. Build creates an applicable historical link on the sidecar's first transition to `building`; activation may separately honour an explicit joint-delivery request for a sidecar that has already entered Build.
