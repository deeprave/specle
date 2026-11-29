# Allow define spike

## Problem

`define` creates change, bugfix and refactor specs, while `spike` currently both defines and conducts an investigation. Its creation instructions also appear in the same workflow that activation invokes for an existing spike, leaving the two entry paths unclear.

## Goal

Extend `define` to create an unselected `kind: spike` spec at `defined`. Make activation commence that existing spec and make `spike` own the investigation and its outcome rather than duplicating definition.

## Findings representation

The current `findings.json` combines the initial question, hypothesis, scope and effort with results, recommendations, risks, lifecycle status and a resulting spec reference. The user considers this representation questionable. Investigate how definition and investigation outcomes should be represented and bring a concrete recommendation to the user before making a material data-model or schema decision. Do not assume `findings.json` must be retained, removed or replaced.

## Boundaries and verification

This is independent future work; the current rename migration limits `define` to change, bugfix and refactor. Preserve the selected normal spec during definition and preserve read-only, time-boxed spike execution. Audit activation, lifecycle guidance, skill inventories, status and relevant validation. Verify creating a defined spike does not commence it, and activating an existing spike conducts the investigation without creating another record. Do not bump any API or schema version without explicit user authorisation and justification.
