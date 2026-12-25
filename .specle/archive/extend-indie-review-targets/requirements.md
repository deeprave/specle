# Requirements: extend independent review targets

## Requested subjects

1. `indie-review` SHALL accept an identifiable subject or scope requested by the user, rather than restricting reviews to a fixed set of Git comparison modes. Supported examples include a document, multiple documents, a complete Specle change and its planning artifacts, a directory, a codebase and an accessible GitHub repository.
2. The existing uncommitted, worktree, branch and PR comparison modes SHALL remain available with their established scope and relevant Git evidence. A user who explicitly requests a complete artifact or repository SHALL NOT receive only a diff unless they choose that scope.
   Uncommitted changes remain the default. Support explicitly requested branch and PR comparisons in another accessible repository as well as in the current repository.
3. The skill SHALL identify the requested subject, scope and relevant sources clearly for each reviewer and for later collation. Where identity or access is unclear, request the information needed instead of guessing. Do not require a selected change or branch when neither applies to the requested subject.
4. Work with the user's authorised and available sources. Report inaccessible subjects or host limitations; do not silently substitute or narrow the subject. For scopes too large to review meaningfully, report the limitation and discuss a suitable division or narrower scope with the user.
5. Determine review output locations consistently across clients even when a related change or repository cannot be established. A review without an associated change in the current codebase SHALL use a review directory name beginning with `-`, and output locations SHALL avoid collisions with existing changes and unrelated review subjects.

## Subject-aware review

1. Adapt the review instructions to the subject and the user's stated focus. For a plan or change definition, cover relevant completeness, consistency, assumptions, feasibility and alignment of story, requirements, design, acceptance criteria and tasks. For code or a repository, apply the requested scope and relevant quality, correctness and security guidance.
2. Preserve independent reviewers, configured clients, user-owned prompts, direct JSON output, review versioning, same-target collation, prior decisions, failure reporting and user-led triage. User-provided review focus SHALL be included without replacing the user-owned prompt or silently changing its content.
3. Extend the findings contract to identify non-Git subjects and their applicable evidence without requiring Git base or head refs, a change name or a branch when unavailable or irrelevant. Record meaningful version or snapshot evidence when available; preserve the existing required fingerprint for worktree-based Git reviews. Do not fabricate evidence.
4. Collate only findings for the same identified subject and compatible scope, while preserving reviewer references, relevant earlier decisions and existing decision semantics. A review unrelated to a change in the current codebase SHALL support user-led triage without being forced into an unrelated change. Its findings record SHALL be self-contained and suitable for presentation to an external entity, including each finding's recommendation and disposition; do not send it externally without user direction. Whether the collated record supplies this contract or a separate `.review-findings.json` is used remains a design choice.

## Verification

Exercise complete plan and document reviews, a non-Git or repository-wide scope, and the existing Git modes. Check target and evidence recording, prompt adaptation, findings validation, collation and user-directed handling of missing access or excessive scope. Use representative independent clients where practical and report actual enforcement and limitations.
