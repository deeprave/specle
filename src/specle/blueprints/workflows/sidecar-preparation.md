---
name: sidecar-preparation
description: Prepare an existing sidecar for its calling skill.
usage: Use when a bugfix or refactor skill receives a preparation-only hand-off.
specle_managed: true
specle_version: "1.1.0"
---

# Sidecar preparation

1. Read the named item's status and existing artifacts. Complete only missing or incomplete kind-specific spec and task prerequisites; revisit completed preparation when its spec or design has changed.
2. Do not create another record, select a change, alter delivery relationships, invoke `build`, or execute tasks in preparation-only mode. Report an actionable failure if prerequisites cannot be established.
3. Return the preparation result to the calling skill; it owns continuation. Preserve the caller's bugfix or refactor evidence and its explicit joint-delivery rules.
