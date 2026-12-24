---
name: indie-review
specle_managed: true
specle_version: "1.0.0"
specle_group: Quality
requires:
  - triage
description: >-
  Run independent reviews with configured external agents and collate their findings.
usage: >-
  Use to list reviewers or review a target with one or more configured CLI agents, then triage their findings.
---

# Independent agent review

Use the `control-directory` workflow before accessing Specle records.

If control-directory resolution fails, report the diagnostic and stop before choosing findings paths or dispatching reviews. Do not infer a local control directory.

The executing agent coordinates configured external clients directly with the host's process tools. This skill does not require an orchestration script. Reviewers work independently; they do not read or consider one another's reviews. Do not change project files or external services while reviewing, except for the designated findings files. Report the actual enforcement and any limitations of this boundary.

## Resources

Resolve these paths relative to the directory containing this `SKILL.md`, whether installed locally or globally:

- `agents/review-agents.yaml`: user-owned client and instance configuration.
- `resources/reviewer-prompt.md`: user-owned common review prompt.
- `resources/reviewer-<client>-<instance>.md`: optional instance-specific addition; if absent, use `resources/reviewer-<client>.md` when present.
- `resources/review-schema.json`: the managed source-review JSON contract.

Read the YAML on each invocation and the common prompt when preparing a review. Never replace user-edited resources. `specle init` supplies the initial resources; `specle update` supplies missing resources without replacing existing ones.

## List and select agents

For `indie-review list` or a request to list reviewers, show each configured qualified agent, its client, command and availability; do not launch a review. A client is a YAML `clients` entry with a name, description and command. It can contain named instances in `agents` or a single flattened configuration. A client or instance with `disabled: true` is disabled; otherwise it is available only when the configured command is on `PATH`. Report missing commands separately from disabled entries. Presence does not prove product identity, authentication or model access.

A client name selects all its enabled, available instances. A qualified `client-instance` selects one; a flattened client uses its client name. Expand the requested names, remove duplicates and never start a client-instance more than once for a review or concurrently with itself. Do not infer a different client from a command name.

Before starting each selected client-instance, ensure `reviews/` exists under the resolved control directory, then exclusively create `reviews/.<qualified-agent>.lock` as a directory. Directory creation must be atomic and fail if the directory already exists. This coordinates that reviewer across invocations sharing the control directory, regardless of review target. If the directory exists, report that the reviewer is already running or its previous run needs cleanup; do not start it. Do not wait while holding a change operation lock. If atomic exclusive directory creation is unavailable, report the limitation and do not start the reviewer.

Keep the coordination directory until the client process has exited, then remove it. If launching fails before a process starts, remove the directory created by this invocation. On interruption, first ensure the client process has stopped before removing its directory; if that cannot be established, leave the directory in place and report the required user-directed cleanup. Do not remove an existing directory belonging to another invocation. If a previous coordinator stopped and left a directory behind, the user may remove it after confirming its reviewer is no longer running. The executing agent performs this coordination directly; no helper script or new CLI command is needed.

Pass each configured `args` list as separate argument values, without interpreting model, effort, context or other client-specific flags. For a named instance, pass client arguments first, followed by instance arguments. Substitute `{prompt}` with the combined prompt text, `{prompt_file}` with its temporary file path, and `{findings_file}` with the designated output path. When `stdin: "{prompt}"` is configured on an instance or its client, send the combined prompt on standard input. The YAML can use other supported placeholders described below. Do not construct a shell command by concatenating configuration values. If two entries resolve to the same qualified name, report the ambiguity instead of choosing one.

## Resolve the review target

Default to `uncommitted`: staged, unstaged and relevant untracked work against `HEAD`. Also support:

- `worktree`: the current worktree against the configured default upstream and branch, including staged, unstaged and relevant untracked work.
- `branch`: committed current-branch work against the configured default upstream and branch, excluding uncommitted work.
- `pr`: the PR head against its actual merge target, using committed PR contents.

Resolve the actual target identity, comparison refs and revisions from repository and delivery evidence; report unavailable or ambiguous information instead of guessing. Record the related change and/or branch when established. Preserve the selected change and unrelated work. For worktree targets, snapshot the relevant staged and unstaged diffs and the paths and contents of relevant untracked files before execution; compare that evidence after execution and report material changes. For committed targets, compare the resolved refs before and after execution.

For uncommitted work, inspect the staged diff against `HEAD`, the unstaged diff and relevant untracked files as separate evidence. For a worktree comparison, use the configured upstream branch as the staged-diff base and include the unstaged diff and relevant untracked files. For a branch comparison, compare the configured upstream branch with `HEAD`; do not include working-tree changes. For a PR, use its actual base and head and the change-request comparison supplied by its integration. Use the available local upstream ref without silently fetching or changing it, and report the resolved ref and revision so its freshness is clear.

Record base and head as resolved commit IDs. For an uncommitted or worktree review, the head is the current `HEAD` commit; describe the additional working-tree contents with a separate `worktree_fingerprint` rather than replacing the head revision with a description.

If the PR integration cannot return its diff, use its recorded base and head revisions with the locally available Git objects and the integration's comparison semantics, such as the merge base for a GitHub PR. Report missing objects or an unknown comparison instead of guessing or silently fetching.

## Prepare and dispatch

Determine a full findings path for each qualified agent. By default use `.specle/reviews/<change-or-branch-slug>/<qualified-agent>.json` under the resolved control directory. Support an explicitly requested output path; when several agents are selected, determine a distinct path for each before launch. Keep filenames stable, without dates or versions. Do not overwrite another agent's findings.

For each agent, inspect only its own previous source file when present to determine the next review version. Provide the reviewer with a pre-prompt containing the target, revision evidence, relevant change and branch, the client and instance, the required `resources/review-schema.json` contract, next version, output path, read-only boundary and instruction not to read other reviews. Append the common prompt and the selected instance-specific or client-specific prompt. Substitute `{target}`, `{change}`, `{branch}`, `{base}`, `{head}`, `{findings_file}` and `{prompt_file}` when available. Use empty values only where the context is genuinely unavailable; never invent a ref, revision or identity.

Write each combined prompt to a uniquely named file in the host's temporary directory outside the reviewed worktree, then supply the prompt file, prompt argument or standard input according to that instance's configuration. Launch the selected independent clients concurrently when the host supports it, retain each process handle and wait for all of them. Each reviewer must write its findings **directly** to its designated JSON file. Remove temporary prompt files when finished. Do not use a temporary findings-publication protocol. A failed, interrupted, missing or invalid result is not a successful review with zero findings.

## Source review format

Require each reviewer to produce a JSON object containing:

- `version`: an incrementing integer for that agent's review of this target.
- `reviewed_at`: local ISO date and time with time zone offset, at the time the review is written.
- `target`: an object containing `kind`, `identity`, `base` and `head`; include a worktree snapshot fingerprint when applicable. Record the related change and/or branch in `change` or `branch`.
- `client` and qualified `agent`, plus an outcome distinguishing a completed review.
- `items`: findings with a short mnemonic `id`, a self-contained `description`, an `evidence` statement and `references` identifying relevant files and lines, PR threads or other sources.

Record model, effort, context window and other tuning details only when useful information is reported by the agent output. Do not infer them from configured arguments. Later versions may refer to earlier findings but need not retain obsolete items or earlier versions.

## Collate and triage

After every dispatched client finishes, report failures and validate the usable source reviews against `resources/review-schema.json`, including date-time format checking. Confirm the review identifies the expected client, instance, target and incremented version for this run. A zero process exit does not establish success without a valid new findings file; an unchanged previous file is not a new result. Preserve the distinction between an incomplete set and a successful set with no findings. Collate only reviews against the same target identity. Use the current context, recorded revisions and existing triage decisions to choose relevant reviews. Where the work has changed or a review is older, check the finding against current evidence; do not discard an unexamined finding solely because it is older.

Match duplicate reports by the underlying defect, affected behaviour and evidence rather than by wording or agent ID alone. Retain all reporting reviewers and source references. Keep distinct defects separate; triage may later mark another item as a duplicate and identify its counterpart. Write a stable `.collated.json` in the target review directory, with an incrementing collation version, local ISO date and time with time zone, target evidence, source identities and consolidated `items` compatible with the triage source format. Retain relevant prior triage decisions for resumption using their canonical values: `accept`, `decline`, `defer`, `vary`, `skip`, and `duplicate`. Do not store their rationale in the collated review. If new evidence materially changes a previously decided finding, present it for user discussion rather than silently carrying the old decision forward. Recording a triage decision does not create a new review version. Obsolete items need not be retained. Preserve the authoritative change-local review and dispatch records.

A recommendation that conflicts with project policy does not invalidate a real bug. Keep the finding, identify the conflict and propose a compliant alternative for user-led variation. Do not automatically decide dispositions. Present the collected results directly to `triage` using its external-source workflow; if no target change can be established, follow its clarification rule instead of guessing. Never implement fixes, post feedback, or resolve external review threads as part of this skill.
