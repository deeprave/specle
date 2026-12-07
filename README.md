# Specle

[![Tests](https://img.shields.io/github/actions/workflow/status/deeprave/specle/test.yml?branch=main&label=tests&logo=github)](https://github.com/deeprave/specle/actions/workflows/test.yml)
[![Maintenance](https://img.shields.io/badge/maintenance-active-brightgreen.svg)](https://github.com/deeprave/specle)
[![Python versions](https://img.shields.io/badge/python-3.13%20%7C%203.14%20%7C%203.15-blue?logo=python&logoColor=white)](https://github.com/deeprave/specle/actions/workflows/test.yml)

Specle is a set of AI-agent skills for lightweight, change-driven development. It provides a practical way to describe a focused change, work through it with an agent, and keep the resulting work clear and reviewable—without adding unnecessary process.

## What’s included

- Human-friendly Markdown files that document the workflow and its changes.
- Agent skills for guiding the stages of change-driven development.
- A small Python management script, designed to be run through `uvx`.

## Approach

Specle keeps specs small and purposeful. A spec gives people and agents enough shared context to carry out a change, bugfix, refactor or spike while remaining easy to read, discuss, and maintain.

The project is intended to support development workflows where documentation and agent instructions are first-class, rather than an afterthought.

See [the lifecycle reference](docs/LIFECYCLE.md) for the lifecycle implemented today, including its workflow transitions and audit.

## Install as a user tool

Install Specle as a persistent user tool on macOS or Linux:

```console
curl -fsSL https://raw.githubusercontent.com/deeprave/specle/main/install.sh | bash
```

The installer does not modify shell startup files. If uv's tool-bin is already on your `PATH`, run `specle init <target-directory>`; otherwise it prints a fully qualified command for that next step. Configure persistent PATH handling with your own shell policy.

On native Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/deeprave/specle/main/install.ps1 | iex"
```

Each installer reuses `uv` when available; otherwise, it uses Astral's official installer for the paired `uv` and `uvx` tools. It then runs `uv tool install specle`. The installers do not initialise a project or infer its directory. Choose the target yourself after installation:

```console
specle init <target-directory>
```

## Initialise an installation

Initialise the reusable Specle distribution at an explicit, existing target directory:

```console
uvx specle init /path/to/project
```

This installs the packaged skills and policies into `/path/to/project/.agents/`, generates `skills/specle/index.json`, and establishes root and shared `AGENTS.md` entrypoints without replacing existing instructions. It does not assume the current directory or create project guidance. If `.claude/` or `CLAUDE.md` exists, it also establishes a Claude entrypoint and missing links to managed skills. If a managed skill, policy document, or index already exists, the command stops before writing; rerun with `--force` to replace only those managed destinations.

## Update an installation

Preview a managed distribution update before writing it:

```console
uvx specle update /path/to/project --dry-run
```

Managed skills and policies are updated when their installed `specle_version` is missing or older than the blueprint version; retired managed entries are removed. Matching versions are left in place. A newer installed version blocks the whole update unless `--force` explicitly authorizes its replacement with the older blueprint. An unmanaged skill or policy collision requires confirmation. If any confirmation is required, the update reports all conflicts and makes no changes. Rerun with `--yes` to approve the conflicts, or use `--force` for the broader init-equivalent managed replacement. Version equality does not establish that installed content is unmodified.

Standalone launcher, client-integration, and project-bootstrap commands are deliberately deferred to later changes.

## JSON schemas

Specle distributes versioned JSON Schema contracts for its shared agent-managed records. Export a portable schema tree for external tools or integrations with:

```console
uvx specle schemas export /path/to/schemas
```

Use `--force` only when intentionally replacing an existing export. See [the layout and contract reference](docs/LAYOUT.md#json-contracts).

## Skill inventory

In this repository, `src/specle/blueprints/` is the canonical source inventory of the portable `AGENTS.md`, reusable skill blueprints, and steering documents. Each skill blueprint declares a human-facing `specle_group`, concise `description`, detailed `usage`, and its direct `requires` dependencies in frontmatter. Skills and policies with `specle_managed: true` belong to the Specle managed inventory; `specle_group` groups managed skills.

## Status

Run `specle status` to see the selected change, local sidecars, Git worktree summary, and concise optional context. The command is read-only and does not list changed paths. Use `specle status --markdown` to output Markdown source.

Run `specle specs --markdown` to render the active spec inventory as a Markdown table. Add `--archive` to list archived specs instead. Markdown, CSV, and JSON output options are mutually exclusive.

Use `specle spec --spec`, `--requirements`, `--design`, `--capability`, `--tasks`, or `--status` to display an artifact for the selected spec; add a spec name to select an active or archived spec explicitly. Status is rendered as YAML. Use `specle spec <name>` without an artifact option to display a current capability record.

Use `specle reconcile list` to discover collisions and invalid names, then `specle reconcile diagnose [<name>]` to see a concise recommendation and any unique files at risk. A name is optional when only one issue exists. After reviewing the diagnosis, select `--keep-archive`, `--keep-active`, `--rename-active <new-name>`, or `--repair` with `diagnose`. A keep action removes the other record and its unique files before repairing the survivor's name. `--repair` handles applicable status and name repairs and reports each outcome; use `--repair <new-name>` when the existing name cannot be repaired by lowercasing. Spec names must be lowercase and start and end with a letter or digit.

Use the `syncspecs` skill to preview or deliver pending spec, archive and capability inventory changes, or to check an existing change request. Preview can focus on a named spec and is read-only. Delivery requires the configured default branch and no active work, and follows `.agents/project/delivery.json` and the project delivery policy without assuming a particular hosting backend.

Use the `session` skill to start an independent session for a named spec, list known sessions across worktrees, or clean up a safely removable worktree. Session creation depends on the active host's capabilities and requires the spec to exist in the configured committed base.

## Capability records

Current capabilities and significant decisions live in `.specle/capability/`. Design consults these records; `distil` then creates a per-spec `capabilities.md` proposal when capabilities are affected. Completion applies the final proposal before archiving the spec; cancellation leaves the current roster unchanged.
