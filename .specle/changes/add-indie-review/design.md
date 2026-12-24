# Design: independent CLI-agent review

## Overview

`indie-review` is a managed skill. Its executing agent reads user-owned configuration and prompt resources, uses the host's process tools to launch the configured external clients directly, waits for their independent reviews, collates their findings and hands them to `triage`. No separate orchestration script is required. Launch independent clients concurrently when the host supports it; report an inability to carry out the requested execution rather than claiming a completed review. An atomically created `reviews/.<qualified-agent>.lock` directory under the resolved control directory prevents the same configured reviewer from running concurrently across invocations sharing that control directory. Remove it only after the process exits; an interrupted run that cannot establish process termination leaves it for user-directed cleanup.

```text
indie-review request
  → resolve target and configured agent instances
  → compose one prompt and determine one findings path per instance
  → launch independent client processes; wait for all
  → inspect their JSON results and prior triage decisions
  → collate same-target findings → triage
```

Triage and resolution also support evidence gathered during planning, build and other active decision points. Early scopes retain the original lifecycle status and return to that point after no-action decisions; accepted revisions follow the appropriate existing planning or build route. The existing `review` skill remains the local independent review gate. `triage` owns user decisions and the authoritative change-local review record. `indie-review` produces source reviews and a transient collation, not fixes or external review comments.

The automation policy defers to the triage workflow for the applicable hand-off. The source-review schema requires a worktree fingerprint for `uncommitted` and `worktree` targets, and collation retains the canonical triage decision values without renaming them.

## Skill resources and distribution

Package a managed `SKILL.md` and user-owned resources inside the skill:

```text
indie-review/
├── SKILL.md
├── agents/review-agents.yaml
└── resources/
    ├── reviewer-prompt.md
    └── reviewer-<client>[-<instance>].md
```

Resolve paths relative to the actual skill directory, including global installations. `specle init` installs the packaged resources. `specle update`, including force and an otherwise no-op update, adds each supplied user-owned resource only when missing and never overwrites an existing copy. Only these designated user-owned resources get this treatment; managed skill files continue their existing update behavior. Existing inventory code stages every packaged file on a skill upgrade, and its no-op path does not restore missing skill resources, so distribution and update planning need explicit support for these behaviors. Preserve unrelated project files and do not treat user configuration as managed metadata.

## Agent configuration and availability

`agents/review-agents.yaml` contains a `clients` sequence. Each client has a name, description, command and either named instances under `agents` or flattened arguments for a single agent. Arguments are a list passed as distinct argv elements; Specle does not interpret model, effort or other client-specific flags. User-defined clients use the same configuration and do not need a code change. A client or instance may set `disabled: true`.

A client selection expands to all enabled instances whose configured command is available on `PATH`. A qualified `client-instance` selects one; a flattened client uses its own name. Deduplicate expanded selections and never start the same combination more than once in a review or concurrently with itself. Use host-provided process coordination where available and report any limitation that prevents this guarantee. `indie-review list` lists client/instance names and whether each is enabled, disabled or missing its command; it starts no review.

Investigate actual invocations for Junie, Claude Code, Matilda, Codex, Kiro CLI, Cursor's `agent`, Grok and GitHub Copilot CLI, recording which examples have been verified. On this machine both `/opt/homebrew/bin/agent` and `/opt/homebrew/bin/grok` point to Grok Build; command presence alone does not establish which product an executable represents. Do not replace a user's chosen command or claim verified support for an untested interface.

## Targets and prompts

Resolve `uncommitted` versus `HEAD` by default; `worktree` versus the configured upstream/default branch; `branch` versus that upstream/default branch; and `pr` versus its actual merge target. Record target identity and resolved base/head evidence. Worktree scopes include staged, unstaged and relevant untracked files; branch and PR scopes use committed contents. Report unavailable or ambiguous target evidence rather than guessing.

For each selected instance, construct a pre-prompt identifying the target, revisions, allowed work, required source-review JSON and the designated findings file. Append `resources/reviewer-prompt.md`, then the instance-specific `reviewer-<client>-<instance>.md` if present, otherwise `reviewer-<client>.md` if present. Substitute the resolved values, including `{prompt_file}` in command arguments and `{findings_file}` in the prompt or arguments. Write the combined prompt to a temporary file and supply the prompt file, prompt text argument or standard input as required by the configured client. Remove the temporary prompt after the run. Do not interpret client tuning flags or add a shell layer merely to assemble arguments.

The common brief covers correctness, accuracy, security, quality, best practices, extraction of common functionality and an adversarial examination of gaps and assumptions. Each reviewer may consult only its own prior source review and must not read or consider adjacent agents' reviews. The instruction limits work to read-only review except for the assigned findings file; report whether the host or client actually enforces that boundary.

## Findings, collation and handoff

Determine a stable absolute findings path per qualified agent, normally `.specle/reviews/<change-or-branch-slug>/<agent>.json` in the resolved control directory. Support an explicit destination. The executing agent instructs the client to write the specified JSON file directly; there is no temporary findings-publication step. An agent's repeated review increments the version; obsolete findings and earlier versions need not be kept.

The review JSON identifies its version, local ISO datetime with offset, target and revision evidence, related change and/or branch, reviewing client and outcome. Include model and tuning information only when the client output supplies useful information; never infer it from arguments. Each finding has a short mnemonic ID, self-contained description, evidence and references such as paths, line numbers or PR thread IDs. The design may use an explicit source-review schema and an adapter to the existing `specle://schemas/review-findings/1.0` triage format, preserving the user's specified fields without inventing facts.

After all requested clients finish, inspect each result and distinguish missing, failed or invalid output from a successful empty review. Collate only the same target. Use revision evidence and prior decisions to choose relevant results; assess older or changed work against current evidence rather than automatically suppressing it. Match duplicate reports on actual defect and behavior, retain all reporting reviewers and source references, and allow triage to mark later-discovered duplicates. Retain relevant earlier findings and their decision values for interrupted triage; obsolete findings may be dropped. The collation does not carry extra decision rationale. Preserve authoritative change-local triage decisions and retain a real bug when its recommended remedy conflicts with policy, proposing a compliant variation for user decision. Hand the collation directly to `triage` without making decisions or posting feedback.

## Error handling and boundaries

Report unavailable or disabled clients, unsupported host operations, process failure, invalid findings and target ambiguity with the affected agent and target. Do not call a failed or invalid run a clean review. A valid result from one agent remains usable if another fails; disclose the incomplete review set. Check and report revision drift during a run. Preserve selected work, unrelated files and user resources. Do not require an agent to acquire or use credentials through Specle, and do not enable write permissions beyond the user's configured client and host capabilities.

## Capability impact

- **Updated `distribution`:** install user-owned skill resources initially and restore missing resources without overwriting user edits, including no-op and force updates.
- **Updated `review` and `workflow-help`:** external independent multi-agent source reviews, same-target collation and direct user-led triage handoff.
- **Updated `managed-workflows` if needed:** preserve the existing skill-relative resource resolution and reuse conventions without turning user resources into managed workflows.

## Verification strategy

Use behavior-based tests for initial installation, ordinary/no-op/force update and preservation of edited resources; configuration and availability selection including flattened and named agents; duplicate expansion; target and prompt construction; versioned direct source results; semantic collation and triage continuation; and concrete failure reports. Exercise representative real or supported client interfaces where practical, recording what was actually verified, without making live client availability a false guarantee. Test the supported behavior and contracts, not the absence of old commands or implementation symbols. Run the project pytest, Ruff, formatting and type checks, documentation checks and Specle validation.
