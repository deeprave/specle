# Add independent CLI-agent review

## Problem

Specle can delegate an independent review and triage external findings, but it has no common way to dispatch multiple external CLI agents against the same target, collect their findings and present a consolidated review for triage. Clients differ in their command lines, prompt input and available models.

## Outcome

Provide an `indie-review` skill that discovers configured agents, dispatches the requested agents independently against a resolved target, waits for them, collates their evidence-backed findings and hands the result directly to user-led triage. Existing review and triage responsibilities remain distinct; the skill does not decide findings, fix code or post feedback.

The skill's executing agent manages client processes directly through the host's available process tools. Launch independent clients concurrently where the host supports it; do not add a separate orchestration script. Report host limitations when the requested execution cannot be supported.

The default target is uncommitted work against `HEAD`. Also support the worktree against the configured upstream and default branch, the committed branch against that upstream and branch, and a PR against its actual merge target. Capture target identity and revision evidence; staged, unstaged and relevant untracked files belong to worktree targets, not committed branch or PR targets. Uncommitted and worktree source reviews include a fingerprint identifying the reviewed snapshot.

## User-owned skill resources

Install `agents/review-agents.yaml`, `resources/reviewer-prompt.md` and applicable agent-specific prompts with the skill. These resources are user-owned: `specle init` supplies them and `specle update` supplies each only when missing, preserving edits. The skill resolves resources relative to its own directory whether installed locally or globally.

The YAML describes an open-ended set of clients, their commands and either named agent instances or one flattened agent. Arguments are explicit lists containing the client's actual flags, including model, effort or context settings as applicable; Specle passes them through without guessing their meanings. Investigate Junie, Claude Code, Matilda, Codex, Kiro CLI, Cursor's `agent`, Grok and GitHub Copilot CLI, and allow users to configure other clients without changing Specle code. Do not claim an interface or flag works without evidence.

A client name selects all its enabled, available instances. A qualified `client-instance` selects one; a flattened client uses its own name. Availability requires the command on `PATH` and no applicable `disabled: true`. `$indie-review list` reports configured agents and availability without starting reviews. Overlapping selections run each qualified agent once, and the same client-instance must never run concurrently with itself.

For each run, construct a pre-prompt stating the target and revision evidence, required JSON and designated findings path. Combine it with `resources/reviewer-prompt.md` and, if present, the preferred `resources/reviewer-<client>-<instance>.md`, otherwise `resources/reviewer-<client>.md`. Substitute supported placeholders and provide the combined prompt in the form required by the client. `{prompt_file}` identifies the resolved temporary combined prompt file; `{findings_file}` identifies the designated JSON output. Clean up temporary prompts after use.

## Findings and collation

Each agent writes directly to its designated stable JSON file, normally `.specle/reviews/<change-or-branch-slug>/<client-instance>.json`, with an explicit output path also supported. Filenames contain no timestamp or version. A repeated review increments its version; obsolete findings and earlier versions need not be retained. Reviews are independent: an agent may read its own previous review but must not read or consider other agents' reviews.

Each review records its version, local ISO date and time with timezone, target and resolved revision evidence, related change and/or branch, client and outcome. Record model, effort, context window or other tuning details only when useful information is available from the agent's output; do not guess from arguments. Each finding has a short mnemonic ID, a self-contained description, an evidence statement and source references such as file locations or PR thread IDs.

Collate only reviews of the same target. Use context, revision evidence and prior triage decisions to select relevant unexamined reviews; check older findings against the current work instead of silently discarding them. Deduplicate the same underlying defect across reviewers while retaining all their references; triage can mark a less-obvious duplicate later. Preserve triaged findings and their canonical `accept`, `decline`, `defer`, `vary`, `skip`, and `duplicate` decisions for interrupted triage, but keep no extra decision rationale in the collated record; obsolete findings need not be retained. A policy-conflicting recommendation does not eliminate a real bug: present a compliant alternative for user-led vary triage. Distinguish failed or invalid runs from a successful review with no findings.

## Boundaries and verification direction

Reviewers are instructed to remain read-only except for their assigned JSON output; report actual enforcement and limitations. Examine correctness, accuracy, security, code quality, relevant best practices, opportunities for shared functionality, and gaps or unreliable assumptions using concrete evidence. Preserve unrelated files and work; do not silently replace authoritative triage decisions.

Verify target resolution, agent discovery and selection, resource ownership, representative client invocations, prompt composition, direct JSON output and versioning, same-target collation, duplicate and prior-decision handling, failure reporting and the triage handoff. `add-agent-integration-test` is independent and does not impose its disposable-project evaluation on this change.
