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

When this skill is installed locally, resolve these paths relative to the directory containing this `SKILL.md`. When managed guidance is in a shared control directory, resolve the three user-owned paths under the current worktree's `.agents/project/indie-review/`; resolve the managed schema relative to this `SKILL.md`:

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
- `subject`: any other identifiable subject and requested scope, such as complete documents, a change plan, a directory, a codebase or a repository. Review the complete requested material rather than limiting it to a diff.

Branch and PR comparisons may identify another repository. Resolve the repository and comparison using the requested source and the host's available access; do not silently substitute the current repository. For any subject, identify its complete scope and available sources before dispatch. If access or identity is unclear, report what is missing and ask for direction. If the requested scope is too large to review adequately, explain the limitation and discuss partitioning or narrowing with the user; do not silently change the scope.

Resolve the actual target identity and scope from the request and available evidence; resolve comparison refs and revisions when relevant. Record the related change and/or branch when established, without requiring either for a standalone subject. Preserve the selected change and unrelated work. For worktree targets, snapshot the relevant staged and unstaged diffs and the paths and contents of relevant untracked files before execution; compare that evidence after execution and report material changes. For committed targets, compare the resolved refs before and after execution. For other subjects, record meaningful revision or snapshot evidence when available without inventing Git metadata.

Use a stable identity for the subject: resolve a local file, directory or repository to its absolute canonical path, and use the requested credential-free repository or document identifier for a remote subject. For another subject, use its supplied identity or a stable identifier derived from the material without guessing a repository or change. Preserve the exact identity, including path whitespace and Unicode representation. For a complete subject use the scope `complete`; for Git modes use `uncommitted`, `worktree`, `branch:<base-ref>...<head-ref>`, or `pr:<identifier>` as applicable. Use stable ref names for branch scope and record resolved commit IDs separately as revision evidence. For a requested subset, use a concise scope identifying that subset. Normalize scope whitespace and Unicode to NFC. Keep review focus separate from scope when it does not change which material is reviewed. Resolve this pair once and pass the same values to every reviewer.

For uncommitted work, inspect the staged diff against `HEAD`, the unstaged diff and relevant untracked files as separate evidence. For a worktree comparison, use the configured upstream branch as the staged-diff base and include the unstaged diff and relevant untracked files. For a branch comparison, compare the configured upstream branch with `HEAD`; do not include working-tree changes. For a PR, use its actual base and head and the change-request comparison supplied by its integration. Use the available local upstream ref without silently fetching or changing it, and report the resolved ref and revision so its freshness is clear.

For Git comparisons, record base and head as resolved commit IDs. For an uncommitted or worktree review, the head is the current `HEAD` commit; describe the additional working-tree contents with a separate `worktree_fingerprint` rather than replacing the head revision with a description. A `subject` target records its identity and scope and need not have Git refs.

If the PR integration cannot return its diff, use its recorded base and head revisions with the locally available Git objects and the integration's comparison semantics, such as the merge base for a GitHub PR. Report missing objects or an unknown comparison instead of guessing or silently fetching.

## Prepare and dispatch

Determine a full findings path for each qualified agent under the resolved control directory's `reviews/`. For a current-project change, use its change name as the review directory. Otherwise use a directory beginning with `-`, a readable subject label and a deterministic suffix derived from the normalized subject identity and scope. Use the same directory for every client in the review. Check the existing recorded target before reusing a directory; if its identity or scope differs, choose a distinct stable directory without overwriting it or a change's review directory. Do not invent a change or repository solely to name an output. Support an explicitly requested output path; when several agents are selected, determine a distinct path for each before launch. Keep filenames stable, without dates or versions. Do not overwrite another agent's findings.

For the default standalone directory, encode the JSON array `[identity, scope]` as UTF-8 with `ensure_ascii=false` and compact separators, and use the first 12 lowercase hexadecimal characters of its SHA-256 digest as the suffix. Derive the readable label from the identity by lowercasing, replacing runs of characters other than ASCII letters and digits with `-`, stripping leading and trailing hyphens, and taking at most 40 characters; use `review` when empty. Form `-<label>-<suffix>`. Use the same resolved identity and scope in every source review, including Git reviews. When the directory exists, compare its recorded target identity and scope before reuse. If identity or scope differs or cannot be established, retain the directory and derive a distinct name using the full digest and, if needed, a deterministic numeric suffix. Never overwrite an unrelated record.

For each agent, inspect only its own previous source file when present to determine the next review version. Provide the reviewer with a pre-prompt containing the requested subject and full scope, user-specified focus, applicable evidence, relevant change and branch when known, the client and instance, the required `resources/review-schema.json` contract, next version, output path, read-only boundary and instruction not to read other reviews. For a complete change plan, ask the reviewer to examine the available story, requirements, design, acceptance criteria and tasks together for gaps, consistency, assumptions, feasibility and alignment. Adapt the instructions to other subjects and the requested focus. For standalone findings, ask for a clear recommendation for each finding. Append the common prompt and the selected instance-specific or client-specific prompt without modifying user-owned files. The user's requested subject and scope govern the review when older prompt wording refers only to changes; apply user-owned guidance where compatible, and report an unresolved conflict rather than silently narrowing the request. Substitute `{target}`, `{change}`, `{branch}`, `{base}`, `{head}`, `{findings_file}` and `{prompt_file}` when available. Use empty values only where the context is genuinely unavailable; never invent a ref, revision or identity.

When delegating a review on behalf of a Specle session with reserved changes, include the owning Specle session ID and the names of its relevant reserved changes in each reviewer's pre-prompt. Refer the reviewer to the `reservation` workflow and provide its resolved document path. The reviewer participates on behalf of that session; this does not authorise it to alter reservations or exceed the findings-file write boundary. For a standalone review with no associated Specle session or reservation, omit that context and do not create or invent an identity or reservation.

Write each combined prompt to a uniquely named file in the host's temporary directory outside the reviewed worktree, then supply the prompt file, prompt argument or standard input according to that instance's configuration. Launch the selected independent clients concurrently when the host supports it, retain each process handle and wait for all of them. Each reviewer must write its findings **directly** to its designated JSON file. Remove temporary prompt files when finished. Do not use a temporary findings-publication protocol. A failed, interrupted, missing or invalid result is not a successful review with zero findings.

## Source review format

Require each reviewer to produce a JSON object containing:

- `version`: an incrementing integer for that agent's review of this target.
- `reviewed_at`: local ISO date and time with time zone offset, at the time the review is written.
- `target`: an object containing `kind`, `identity` and `scope`. Git comparison kinds include `base` and `head`, and worktree-based kinds include a worktree snapshot fingerprint. Record the related change and/or branch when established.
- `client` and qualified `agent`, plus an outcome distinguishing a completed review.
- `items`: findings with a short mnemonic `id`, a self-contained `description`, an `evidence` statement and `references` identifying relevant files and lines, PR threads or other sources. Include a recommendation for each standalone finding.

Record model, effort, context window and other tuning details only when useful information is reported by the agent output. Do not infer them from configured arguments. Later versions may refer to earlier findings but need not retain obsolete items or earlier versions.

## Collate and triage

After every dispatched client finishes, report failures and validate the usable source reviews against `resources/review-schema.json`, including date-time format checking. Confirm each new review identifies the expected client, instance, target, requested scope and incremented version for this run. For standalone findings, verify that each recommendation is present before collation. A zero process exit does not establish success without a valid new findings file; an unchanged previous file is not a new result. Preserve the distinction between an incomplete set and a successful set with no findings. Collate only reviews against the same target identity and compatible scope. Use the current context, recorded revisions and existing triage decisions to choose relevant reviews. Where the work has changed or a review is older, check the finding against current evidence; do not discard an unexamined finding solely because it is older.

Match duplicate reports by the underlying defect, affected behaviour and evidence rather than by wording or agent ID alone. Retain all reporting reviewers and source references. Keep distinct defects separate; triage may later mark another item as a duplicate and identify its counterpart. Write a stable `.collated.json` in the target review directory, with an incrementing collation version, local ISO date and time with time zone, target evidence, source identities and consolidated `items` compatible with the triage source format. For a standalone review, include each finding's description, evidence, references, recommendation and `decision` field so the record can be presented externally after triage. Set `decision` to null until triage records a disposition. Retain relevant prior triage decisions for resumption using their canonical values: `accept`, `decline`, `defer`, `vary`, `skip`, and `duplicate`. Do not store their rationale in the collated review. If new evidence materially changes a previously decided finding, present it for user discussion rather than silently carrying the old decision forward. Recording a triage decision does not create a new review version. Obsolete items need not be retained. Preserve the authoritative change-local review and dispatch records.

A recommendation that conflicts with project policy does not invalidate a real bug. Keep the finding, identify the conflict and propose a compliant alternative for user-led variation. Do not automatically decide dispositions. Present the collected results directly to `triage`: use the change-linked workflow when a related change is established, or explicitly provide the standalone collation when no current-project change is involved. Never attach a standalone review to an unrelated change. Never implement fixes, post feedback, or resolve external review threads as part of this skill.
