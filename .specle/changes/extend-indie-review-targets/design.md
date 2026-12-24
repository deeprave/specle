# Design: extend independent review targets

## Overview

The executing agent continues to run configured independent clients through the existing `indie-review` skill. It resolves the user's requested subject and scope first, prepares a subject-aware pre-prompt, dispatches clients, validates and collates results, then hands them to change-linked or standalone triage. The existing uncommitted comparison remains the default. No new CLI command or orchestration script is needed.

## Target and evidence

Keep the established `uncommitted`, `worktree`, `branch` and `pr` target kinds and their current Git evidence requirements. Support explicitly named repositories for branch and PR requests as well as the current repository. Add a general subject target for arbitrary user-requested documents, change artifacts, directories, codebases, repositories and other identifiable material. Its identity and scope describe what the reviewer should examine; optional evidence records an available revision or snapshot without requiring Git or inventing values. The Git worktree kinds continue to require their worktree fingerprint.

Use the same normalized target identity and scope across every client in one review and in its output. Derive a stable, readable output directory for a review without a current-project change using a leading `-` and a deterministic identity suffix. Check an existing directory's recorded target before reuse, and disambiguate a collision without overwriting another subject or an existing change. Retain the existing change directory convention when a current-project change is involved. Exact human-readable labels do not determine equivalence; subject identity and compatible scope do.

For another repository, use the user's explicit repository and the host's available access. Resolve its actual branch, PR target and evidence when requested and available; do not silently substitute the current repository. If access or scope cannot be established, report the issue and request the missing direction. For an oversized scope, discuss partitioning or narrowing without silently changing the request.

## Prompt and findings

Generate a managed pre-prompt that states the full requested subject, scope, applicable evidence, findings contract and user focus. For a complete change plan, explicitly ask for consistency and gaps across available story, requirements, design, acceptance and tasks. For documents, review the requested complete artifacts. Retain the user-owned common and optional client-specific prompt resources without overwriting existing installations; update the packaged default prompt for new installations while ensuring the generated pre-prompt supplies the new scope instructions to existing ones.

Extend the managed review schema to accept the general subject without mandatory Git refs, change or branch. Require the requested scope on every newly produced review, including Git comparisons, and validate it against the requested scope. Preserve existing source-review fields, versioning and conditional Git evidence for established comparison kinds. Source findings include a recommendation when standalone triage must present them externally; a disposition may be unset until the user decides. Do not infer a model or tuning value from arguments.

## Collation and triage

Extend the existing `.collated.json` to provide a self-contained, externally presentable finding for standalone reviews, including description, evidence, references, recommendation and disposition. Reuse this record rather than introducing another file unless implementation demonstrates a concrete need. Preserve canonical decision values and the earlier rule that the collation does not need decision rationale. Never post or send findings without user direction.

Extend `triage` to accept an explicitly supplied standalone collation without requiring or mutating an unrelated change record. Present findings one at a time under existing policy, persist each decision to the standalone record for resumption, and leave accepted follow-up to user direction. Change-linked triage continues to use its authoritative change-local record and lifecycle rules. Collate only compatible scopes of the same identified subject; retain reviewer references and relevant prior decisions.

## Capabilities

- **Updated: review** — subject-aware independent reviews, evidence and standalone triage.
- **Updated: workflow-help** — describe arbitrary targets and standalone findings.

## Verification

Add meaningful behavioural checks for schema-valid general subjects and established Git targets, prompt and scope instructions, canonical decision retention and installed/blueprint parity. Exercise a complete plan, a standalone document, a repository-wide scope and an explicit other-repository branch or PR using representative clients or disposable fixtures where practical. Verify standalone triage can retain recommendations and dispositions without changing a Specle change. Use supported behaviour tests, not negative tests for removed interfaces. Run pytest, Ruff, formatting, type checking, Specle validation and applicable documentation checks.
