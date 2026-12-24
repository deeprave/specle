# Requirements: independent CLI-agent review

## Configure and discover agents

1. Provide an `indie-review` skill using user-owned `agents/review-agents.yaml` relative to the installed skill directory. Install initial resources during `specle init`; `specle update` supplies each resource only when missing and preserves user edits.
2. YAML SHALL describe clients, their commands and named agent instances, or a flattened single-agent client. An agent is available when its client command is on `PATH` and neither its client nor instance is disabled.
3. A client name selects all its available instances; `client-instance` selects one. A flattened client uses its client name. `indie-review list` reports configuration and availability without launching a review.
4. Deduplicate overlapping selections and never run the same client-instance concurrently with itself, including across invocations.
5. User-configured argument lists SHALL carry the actual client flags and tuning choices without Specle interpreting or guessing their meanings. Allow users to add clients without code changes. Investigate Junie, Claude Code, Matilda, Codex, Kiro CLI, Cursor `agent`, Grok and GitHub Copilot CLI; report verification and availability accurately.

## Prepare and dispatch independent reviews

1. Support uncommitted work versus `HEAD` by default, worktree versus configured upstream/default branch, committed branch versus upstream/default branch, and PR head versus its actual merge target. Resolve and record target identity and revisions. Worktree targets include staged, unstaged and relevant untracked work; branch and PR targets cover committed work. Require a worktree fingerprint in source reviews for uncommitted and worktree targets.
2. Dispatch requested agents independently against the same resolved target, wait for all of them, and collect their results. A reviewer may read its own earlier review but SHALL NOT read or consider other agents' reviews.
   The skill's executing agent manages client processes through the host's process tools, launches them concurrently when supported, and does not require a separate orchestration script. Report host limitations that prevent the requested execution.
3. Generate a pre-prompt with the target, revisions, JSON contract, findings path and review boundaries. Combine the user-owned common prompt with the preferred instance-specific prompt, falling back to the client-specific prompt when present.
4. Provide placeholder substitution including `{prompt_file}` for the resolved temporary combined prompt and `{findings_file}` for the determined JSON output. Support the prompt input form required by each configured client; remove temporary prompts after use.
5. Supply a thorough evidence-led review brief covering correctness, accuracy, security, code quality, relevant best practices, shared functionality and adversarial examination of gaps and assumptions. Instruct agents to be read-only except for their designated findings output and report actual enforcement and limitations.

## Findings and collation

1. Each reviewer SHALL write directly to the full output path determined by `indie-review`; default to `.specle/reviews/<change-or-branch-slug>/<client-instance>.json` in the resolved control directory and allow an explicit output path. Filenames do not contain version or timestamp. Repeated reviews increment their version and need not retain obsolete findings or earlier versions.
2. Each review records its version, local ISO date/time with timezone, target, revision evidence, related change and/or branch, client and outcome. Include model and relevant tuning information only when gleaned from agent output; omit unavailable information rather than guessing from arguments.
3. Each finding has a short mnemonic ID, a self-contained description, evidence statement and source references, including file locations or PR thread IDs when applicable.
4. Collate only reviews against the same target. Use context, revisions and existing triage decisions to select relevant reviews, identify changed or older work and assess its findings against the current target. Do not silently discard an unexamined finding merely because it is older.
5. Deduplicate the same underlying defect across reviewers based on behavior and evidence, preserving all contributing source references. Triage may identify and mark a duplicate later. Carry forward relevant prior decisions using the canonical `accept`, `decline`, `defer`, `vary`, `skip`, and `duplicate` values; preserve triaged findings and decision values for interrupted triage, but do not store decision rationale in the collated record. Obsolete findings need not be retained.
6. Assess policy conflicts in context: a real defect remains triageable when a recommendation conflicts with policy, with a compliant alternative proposed for a user-led vary decision. Do not automatically decide findings.
7. Permit evidence-led triage and resolution at planning, build and other active decision points, preserving the originating stage unless a chosen follow-up changes it. A no-action early triage resumes that decision point rather than jumping to verification or delivery.
8. Report unsuccessful, interrupted or invalid reviews distinctly from a successful review with no findings. After collecting usable results, hand the collation directly to user-led `triage`; do not fix code, post feedback or silently overwrite authoritative triage decisions.

## Verification

Exercise supported targets and revision evidence, available and disabled agent selection, user-owned resource preservation, prompt composition and input, direct JSON files and versioning, independence and duplicate selection, same-target collation and prior decisions, review failure reporting, and triage handoff. Verify representative real or supported client interfaces without assuming unavailable client behavior. Preserve existing selection and unrelated work.
