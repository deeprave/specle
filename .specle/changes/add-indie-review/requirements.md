# Requirements: Add independent CLI-agent review

## Requirement 1: Configure and invoke independent reviewers

1. Specle SHALL provide an `indie-review` skill that starts a fresh independent review using a user-selected external agent and a common review brief.
2. Agent configuration SHALL be supplied in YAML and SHALL support configuring the model and applicable effort for each agent. The skill SHALL pass the configured choices through the selected agent's supported interface and report unsupported or unavailable choices rather than silently substituting them.
3. The design SHALL establish how agent-specific invocation and output handling support a choice of CLI agents, including Junie, Claude Code, Matilda and Codex as candidates, without assuming identical flags, capabilities or model identifiers.
4. The review SHALL avoid modifying project files or external systems, except for its designated findings output. It SHALL accurately report when its read-only boundary is instructional rather than enforced.

## Requirement 2: Review clearly defined targets

1. `uncommitted` SHALL be the default target and SHALL cover staged, unstaged and relevant untracked work against `HEAD`.
2. `worktree` SHALL cover the current worktree against the project's default upstream and default branch, including relevant uncommitted work; `branch` SHALL cover committed current-branch work against that upstream and branch without including uncommitted work.
3. `pr` SHALL review a pull request's head against its actual merge target. Target resolution SHALL establish the actual refs and revisions and report missing or ambiguous information rather than guessing.
4. The review SHALL record its target and resolved revision evidence, and SHALL identify material limitations if the worktree changes during the review. The design SHALL determine snapshot or change-detection mechanics and exact comparison semantics.

## Requirement 3: Apply a thorough review brief

The skill SHALL instruct the reviewer to inspect applicable repository guidance and assess correctness, accuracy, security, code quality, appropriate best practices and opportunities to extract common functionality. It SHALL include an adversarial examination of gaps, contradictions and unreliable assumptions, while requiring findings to identify concrete scenarios and evidence rather than speculative defects.

## Requirement 4: Produce triageable source findings

1. The skill SHALL resolve an agent-specific findings destination to a full path and write JSON there. The default SHALL be `.specle/reviews/<spec-or-branch-slug>/<agent>.json` under the resolved Specle control directory; an explicit output path SHALL be supported.
2. Findings SHALL identify the review source, agent, requested model and effort, target, revision evidence, outcome and individual evidence-backed findings. The design SHALL determine the exact source-review schema and how agent output is normalised.
3. A completed review with no findings SHALL be distinguishable from a failed, interrupted or invalid run. The skill SHALL report errors and limitations without representing them as a clean review.
4. The resulting source review SHALL be usable by Specle triage without silently replacing authoritative review decisions, implementing fixes or posting comments. Existing `review` and `triage` responsibilities SHALL remain distinct.
5. The design SHALL establish collision handling, source-output retention, and configuration ownership and precedence; it SHALL preserve unrelated existing files and work.

## Requirement 5: Verify portable integration

Verification SHALL exercise each review target, result and failure handling, configuration mapping and at least representative supported agent interfaces. It SHALL check that staged, unstaged and relevant untracked work are included where required, that a successful findings file can enter triage, and that existing selection and unrelated work are preserved. Unattended operation and any TUI fallback SHALL reflect actual host and agent capabilities.
