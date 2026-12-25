# Specle

[![Tests](https://img.shields.io/github/actions/workflow/status/deeprave/specle/test.yml?branch=main&label=tests&logo=github)](https://github.com/deeprave/specle/actions/workflows/test.yml)
[![Maintenance](https://img.shields.io/badge/maintenance-active-brightgreen.svg)](https://github.com/deeprave/specle)
[![Python versions](https://img.shields.io/badge/python-3.13%20%7C%203.14%20%7C%203.15-blue?logo=python&logoColor=white)](https://github.com/deeprave/specle/actions/workflows/test.yml)

<!-- markdownlint-disable MD033 -->
<p align="center">
  <img src="https://raw.githubusercontent.com/deeprave/specle/main/specle-icon.svg" alt="Specle icon" width="397">
</p>
<!-- markdownlint-enable MD033 -->

Specle is a set of AI-agent skills for lightweight, change-driven development. It provides a practical way to describe a focused change, work through it with an agent, and keep the resulting work clear and reviewable—without adding unnecessary process.

## What’s included

- Human-friendly Markdown files that document the workflow and its changes.
- Agent skills for guiding the stages of change-driven development.
- A Python CLI for installing and managing Specle guidance.

## Approach

Specle keeps changes focused. A change records enough shared context for people and agents to carry out a feature, bugfix, refactor or spike while remaining easy to read, discuss, and maintain.

The project is intended to support development workflows where documentation and agent instructions are first-class, rather than an afterthought.

Evidence can be reviewed and triaged throughout the workflow, including while discussing a plan or confirming Build alignment. Accepted decisions can lead to revision or other follow-up; when no action remains, work returns to the decision point it left.

See [the lifecycle reference](https://github.com/deeprave/specle/blob/main/docs/LIFECYCLE.md) for the lifecycle implemented today, including its workflow transitions and audit.

## Install as a user tool

Install Specle as a persistent user tool on macOS or Linux:

```console
curl -fsSL https://raw.githubusercontent.com/deeprave/specle/main/install.sh | bash
```

The installer does not modify shell startup files. To run `specle` by name, add uv's tool directory to your `PATH` if it is not already present. Otherwise, use the fully qualified command printed by the installer.

On native Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/deeprave/specle/main/install.ps1 | iex"
```

Each installer reuses `uv` or installs it through Astral. If you already have uv, you can instead install Specle directly:

```console
uv tool install specle
```

To run an individual command without installing the tool, use `uvx specle`, for example `uvx specle init <target-directory>`.

## Initialise an installation

After installation, initialise the reusable Specle distribution at an explicit, existing target directory:

```console
specle init /path/to/project
```

This installs the packaged skills and policies into `/path/to/project/.agents/`, generates `skills/specle/index.json`, and establishes root and shared `AGENTS.md` entrypoints without replacing existing instructions. It does not assume the current directory or create project guidance. If `.claude/` or `CLAUDE.md` exists, it also establishes a Claude entrypoint and missing links to managed skills. If a managed skill, policy document, or index already exists, the command stops before writing; rerun with `--force` to replace only those managed destinations.

## Update an installation

Preview a managed distribution update before writing it:

```console
specle update /path/to/project --dry-run
```

Managed skills and policies are updated when their installed `specle_version` is missing or older than the blueprint version; retired managed entries are removed. Matching versions are left in place. A newer installed version blocks the whole update unless `--force` explicitly authorizes its replacement with the older blueprint. An unmanaged skill or policy collision requires confirmation. If any confirmation is required, the update reports all conflicts and makes no changes. Rerun with `--yes` to approve the conflicts, or use `--force` for the broader init-equivalent managed replacement. Version equality does not establish that installed content is unmodified.

The `indie-review` skill can review Git changes or a requested subject such as a document, plan or codebase. Its reviewer configuration and prompts are user-owned resources: initialisation supplies them, and update restores missing resources without replacing user edits. See [independent reviews](docs/indie-review.md).

Standalone launcher, client-integration, and project-bootstrap commands are deliberately deferred to later changes.

## Skill inventory

In this repository, `src/specle/blueprints/` is the canonical source inventory of the portable `AGENTS.md`, reusable skill blueprints, and steering documents. Each skill blueprint declares a human-facing `specle_group`, concise `description`, detailed `usage`, and its direct `requires` dependencies in frontmatter. Skills and policies with `specle_managed: true` belong to the Specle managed inventory; `specle_group` groups managed skills.

## Command-line interface

The `specle` CLI installs and updates managed guidance, inspects changes and worktree status, and provides tools for validation, troubleshooting and integrations. See [the CLI reference](https://github.com/deeprave/specle/blob/main/SPECLE-CLI.md) for commands, options and examples. Agent skills such as `session` and `sync` provide additional workflow coordination.

## Capability records

Capabilities and significant decisions live in `.specle/capability/`. Content before a pending addendum is confirmed; per-change sections in the addendum describe implemented work awaiting default-branch delivery. Existing documents without an addendum are confirmed. A shared workflow stages and updates those sections, reconciles them when the work reaches the default branch, and removes a cancelled change’s pending sections. `distil` prepares a proposal; `sync` archives completed changes.

For branch-and-PR delivery, `complete` can release the current selection while the PR waits to merge. Before final closure, reactivate the change for follow-up regardless of the original PR state; the follow-up uses a separate PR. Use named completion after delivery without replacing another active change. `sync` can finalise eligible merged deliveries and archive their records. `session clean` prepares a worktree for reuse; `session close` removes a safely disposable linked worktree.
