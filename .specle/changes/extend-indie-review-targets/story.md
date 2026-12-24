# Extend independent review targets

## Problem

`indie-review` currently defines review targets as four Git comparisons. Its reviewer prompt emphasises changes and code, and its findings schema requires Git base and head revisions plus a change or branch. This makes a complete plan, document, codebase or repository difficult to review unless it happens to fit a Git comparison.

## Outcome

Allow a user to request an independent review of any identifiable subject or scope, including individual documents, a change and its story, requirements, design, acceptance criteria and tasks, directories, an entire codebase or a GitHub repository. Retain the existing Git comparison and pull-request review modes as supported targets. A review does not require Git references merely because it uses `indie-review`.

The default remains a review of uncommitted changes. Common requests also include changes on a branch or in a pull request, including one in a different repository. When no change in the current codebase is involved, use a leading hyphen in the review directory name so it cannot be confused with a change name. Choose output locations consistently for all clients and avoid collisions with existing changes and other review subjects.

Adapt the reviewer brief and findings contract to the requested subject. Review plans and documents as complete artifacts when requested, examining coherence, gaps, assumptions, feasibility, and alignment between requirements, acceptance criteria and tasks. Preserve evidence-led findings and user-led triage. Identify the subject and the evidence actually available; include Git revisions, branches and worktree fingerprints when relevant rather than inventing them for non-Git subjects.

Keep reviewer configuration and prompts user-owned, and retain independent execution, stable output, versioning, same-target collation and failure reporting. Access only sources available to the executing environment and authorised for the request. If a scope is too large or unavailable, report the practical limitation and discuss an appropriate division or narrower scope without silently changing what was requested.

Reviews unrelated to a change in the current codebase still need user-led triage and a self-contained findings record suitable for presentation to an external entity, including each finding's recommendation and disposition. Do not attach these findings to an unrelated change or send them externally without direction. Whether the collated record can fulfil this purpose or a separate `.review-findings.json` is needed is a design choice.

## Boundary

This extends the shipped `add-indie-review` capability; it does not reopen or modify that archived change. Exact target representation, evidence identity, prompt composition, and schema evolution are design decisions for this change.
