# Requirements: Add Specle polish

## Context

The project technology guide omits runtime dependencies declared in `pyproject.toml`. Project delivery guidance now requests review responses after follow-up work and makes thread resolution subject to the user’s decision, while the reusable `resolve` skill currently directs review responses and thread resolution before dispatching follow-up work. The `specle` skill presents the installed skill inventory but does not give the requested visual account of lifecycle states and their associated skills.

## Requirements

1. WHEN the project technology guide lists runtime dependencies, it SHALL include all dependencies declared by the package, including `filelock` and `packaging`, without altering package dependencies as part of this documentation correction.
2. WHEN `resolve` handles feedback on a change request, its reusable instructions SHALL follow the timing and response/thread-resolution choices established by the project delivery guidance, including obtaining the user’s decision where the project requires it. It SHALL support both pre-follow-up and post-follow-up timing without claiming follow-up work is complete before it is.
3. WHEN the project specifies responses after follow-up work, `resolve` SHALL preserve enough recorded state to resume and perform the configured response and optional thread resolution after that work completes, without duplicate replies or premature closure. Declined or other no-action decisions SHALL be handled according to the same project timing without requiring nonexistent follow-up work.
4. WHEN the user invokes the `specle` workflow overview, the presentation SHALL include a Mermaid diagram or flowchart using a compact vertical layout showing lifecycle status progression and the skills involved, including the `triage` → `resolve` → `revise` feedback loop and its return to subsequent work. Place review feedback on the left where the renderer permits, and distinguish skill names visually from states and decisions. Use host-provided scrolling and zoom when available; do not promise controls that the renderer does not provide. It SHALL reflect applicable lifecycle differences and avoid presenting unsupported transitions as universal.
5. WHEN a user requests `specle <skill-name>`, THE `specle` skill SHALL provide focused read-only help describing that installed skill’s purpose and supported modes or options using its actual guidance. For example, `specle syncspecs` SHALL explain the `preview` mode without invoking the workflow. If the named skill or its guidance is unavailable, it SHALL report that rather than inventing details.
6. The change SHALL update the packaged and installed skill guidance as applicable and preserve the existing skill index’s role as the source of the installed inventory.

7. THE repository `.specle/.gitignore` and rules established by `specle init` and update SHALL ignore `/current-change`, `/current-sidecars`, `/*.json`, `/*.lock`, `/*.tmp` and `/reviews/`, preserving other existing project rules.

8. WHEN change-request review actions are pending and the recorded follow-up is ready for reconciliation, the lifecycle graph SHALL report `resolve` as the next action before `commit` or `complete`. For previously committed PR work that has returned to approved, it SHALL report commit until the follow-up is delivered. A sidecar committed jointly with its parent is ready for reconciliation when reciprocal relationships and delivery evidence match for the configured delivery model. All relevant unfinished follow-up in the retained review scope SHALL block parent completion, including findings without external actions. Eligible deferred define routes SHALL be reconciled once other follow-up is complete, including when multiple findings share that route.

## Verification

Compare the documented dependency list with `pyproject.toml`; check resolve behaviour for before/after timing, no-action findings, optional thread resolution and retry; verify the displayed diagram against current lifecycle and skill declarations; and exercise named help, including `specle syncspecs`, against the installed guidance. Verify Git ignores the requested paths, including registry temporary files, and that existing user rules survive installation. Use outcome-focused checks and run the project’s applicable quality gates.
