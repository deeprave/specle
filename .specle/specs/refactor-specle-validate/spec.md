# Refactor Specle validate

## Current state

`specle validate` already validates the installed skill inventory, lifecycle graph, generated index, and discovered runtime records. Its target-directory argument is optional in parser shape but the dispatcher rejects omission unless `--blueprint` is used. Other directory-taking commands resolve their targets separately, while commands such as `specs` use the current working directory directly.

Distilled `capabilities.md` proposals describe additions, updates, and deletions in prose. They do not carry a deterministic action mapping, and validate does not check a change's dependencies, directional or reciprocal relationships, or capability proposal against the current capability roster.

## Target state

Refactor command target resolution into one shared, read-only mechanism. An omitted target for every CLI operation that currently accepts a project directory resolves to the current worktree's project root; an explicit target preserves its current meaning. The mechanism must not assume that the shell's current directory is itself the worktree root, and it must retain explicit blueprint-mode behaviour.

Refactor `specle validate` so existing workflow, managed-inventory, lifecycle-graph, index, and runtime-record checks continue unchanged. With no change selector, it additionally validates every discovered active and archived change; an explicit change selector narrows those change-level checks without weakening the established target checks. The final CLI spelling for that selector is a design decision, but it must not make an explicit filesystem target ambiguous with a spec name.

Change-level validation must confirm valid dependency references and directional or reciprocal relationship mappings. For distilled work with a capability proposal, it must validate a structured mapping of each capability action against the current capability roster and relevant explicit prerequisite ordering. Proposals without distilled capability mappings are skipped rather than treated as errors.

Update `distil` to emit explicit capability actions:

- `ADD` creates a capability that does not already exist.
- `UPDATE` changes an existing capability while preserving unaffected material.
- `REPLACE` intentionally supersedes an existing capability.
- `DELETE` intentionally removes an existing capability.

Validation must identify action/roster inconsistencies and capability ordering that requires an explicit dependency. It must not infer dependencies, apply proposals, rewrite capability records, or change lifecycle state.

## Invariants

- Existing `validate` options and blueprint validation remain compatible.
- The refactor remains read-only; diagnostics are deterministic and actionable.
- Current lifecycle and workflow validation remains available whether validating one change or all changes.
- Existing capability documents and proposals without the new mapping remain usable according to an explicit compatibility policy established during design; they are not silently rewritten.
- This refactor does not alter completion, archive, merge, or delivery behaviour.

## Verification direction

Cover omitted and explicit project targets from a nested working directory, target resolution shared by every affected CLI command, blueprint mode, existing validation output and failures, named and all-change validation, malformed/missing dependency and relationship mappings, all four capability actions, conflicting pending actions, required explicit dependency ordering, no-proposal skips, and read-only execution.
