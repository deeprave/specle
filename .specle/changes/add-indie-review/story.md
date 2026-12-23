# Add independent CLI-agent review

## Problem

Specle's review workflow can delegate to an independent agent and triage externally supplied findings, but it does not provide a common way to launch a choice of external CLI or TUI agents with project-appropriate review instructions, configured models, and a findings file ready for triage. These agents differ in invocation, model and effort support, permissions, and output formats.

## Outcome

Provide an `indie-review` skill that delegates a thorough independent review to a configured external agent and produces an agent-specific JSON source review. Agent configuration, including model selection, belongs in YAML rather than requiring model arguments in every invocation. Junie, Claude Code, Matilda and Codex are candidate integrations; verify each supported interface rather than assuming equivalent capabilities or hard-coding model availability.

Support four review targets: uncommitted work against `HEAD` as the default; the current worktree against the configured default upstream and branch; committed current-branch work against that upstream and branch; and a pull request against its actual merge target. Resolve the exact comparison and record what was reviewed. Distinguish worktree changes, including staged, unstaged and relevant untracked files, from committed branch or pull-request contents.

The skill supplies a consistent, thorough review brief covering correctness, accuracy, security, code quality, best practices, appropriate extraction of shared functionality, and an adversarial examination of gaps and unreliable assumptions. Findings must be concrete and supported by evidence. The external reviewer operates read-only apart from its designated findings output; report the actual enforcement and any limitation rather than claiming guarantees the agent or host cannot provide.

Resolve the findings output to a full path for the selected agent. By default use `.specle/reviews/<spec-or-branch-slug>/<agent>.json` in the resolved Specle control directory, and support an explicit output path. Preserve a distinct source review whose findings can be supplied to Specle triage; do not silently make decisions, fix code, post feedback, or overwrite the spec's authoritative review decision record.

## Existing work and boundaries

The existing `review` skill already delegates to an independent agent and `triage` accepts named external findings. This change adds a reusable external-agent handoff and source artifact rather than replacing either workflow. `add-agent-integration-test` separately proposes an end-to-end evaluation of agent-led delivery; this change need not depend on that evaluation or impose its disposable-project scenario.

## Open design questions

Establish YAML configuration location, ownership and precedence, adapter distribution and extension, output-file collision handling, exact findings schema and raw-output retention, and how to detect or avoid changes to a worktree while a review is running. Determine how a TUI-only agent participates when unattended execution is unavailable. Resolve PR discovery, upstream and default-branch evidence, authentication, model and effort capability reporting, and enforced versus instruction-only read-only controls for each agent. Keep these choices open until activation and design.

## Verification direction

Exercise the target-resolution contract, configured agent invocation and result normalisation, including a real or representative supported agent interface. Verify the source findings can be triaged, missing or unsupported agent capabilities are reported, failures are distinct from an empty successful review, and existing selection and unrelated work are preserved.
