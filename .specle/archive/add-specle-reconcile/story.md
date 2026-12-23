# Add Specle reconcile

## Problem

An active and archived spec can share a name after Git restores an earlier copy, or unrelated work can collide. The current command exposes low-level options before making the collision and its likely remedy clear.

## Goal

Provide a non-interactive workflow to list collisions, diagnose the evidence and recommended action, and explicitly keep or rename the appropriate record. Favour a matching terminal archive or an identical archive, while showing unique files and conflicting evidence before an action is chosen. A name alone does not prove that two records represent the same work.

## Direction

Use `specle reconcile list` and `specle reconcile diagnose [<name>]`; omit the name when there is one collision. Offer `--keep-archive`, `--keep-active`, `--rename-active <new-name>` and `--repair`, without interactive prompts or a mandatory `--yes`. Repair performs applicable status and name repairs and reports their outcomes. Diagnose identity first, then use deterministic weighted evidence to recommend a winner with a brief explanation and any unique files at risk. Show an artifact comparison table with identical, added/removed counts or missing-side results, identifying both copies and putting the higher-scored copy on the left. Prefer the archive for equal scores, while retaining uncertainty for conflicting evidence. Do not show full diffs by default or delete automatically. Require lowercase filesystem-safe names for new and renamed specs and report existing uppercase names for repair.

Weight status and lifecycle most heavily, valid recorded review decisions strongly, capabilities, tasks, design and estimate moderately, and spec.md least. Report unique files removed by the user's chosen keep action, including an alternative to the recommendation.

Names must begin and end with a letter or digit. For duplicates, remove the obsolete copy before repairing the survivor's uppercase name; distinct specs are renamed as needed to preserve both. `--repair` handles a standalone uppercase active or archived spec when its lowercase destination is free.

Reconciliation must discover existing names without filtering, flag invalid names and enable their repair. `specs` lists readable records as they exist without case folding or naming validation; an uppercase record remains visible with display status `invalid`, a reconciliation diagnostic and next action.

## Verification

Verify collision and uppercase discovery, diagnosis and recommendations, explicit actions, corrupted and uncertain evidence, lowercase validation, reference updates, failure recovery and project quality gates.

Validation detects case-insensitive duplicates even for invalid names; an exact duplicate in a listing takes precedence over an invalid-name status.

Treat update timestamps as light evidence. Compare review sources, valid decisions and revision dispatches for evidence of a later triage/resolve/revise cycle, without inferring progression from finding counts or assuming the records prove an ordering they do not establish.

Audit the existing evidence weights and ensure corrupted artifacts lower the affected copy’s score. Defer automatic archive rename if references cannot be inspected or are ambiguous. A status repair source needs usable kind and status values without strict schema compliance. Reconciliation reads use an extended spec-specific artifact interface while retaining invalid-name discovery, arbitrary artifact comparison and partial status handling.
