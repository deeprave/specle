# Design: Add initial steering

## Overview

Extend initial distribution setup to establish the project instruction chain without replacing existing documents. Share Claude skill-link handling between initialisation and update, using only the requested existing-project indicators.

## Architecture

A shared async bootstrap component examines the target worktree root and prepares missing instruction files or minimal additions to existing files. Root `AGENTS.md` points to `.agents/AGENTS.md`; the shared entrypoint directs agents to policies, steering, project guidance and skills, and to prompt for onboarding when project guidance is absent. Use the packaged shared entrypoint for a missing file and reconcile its statements with actual installation behaviour. Preserve existing user text and make repeat applications idempotent, including partially present instructions.

After the managed distribution has been installed or updated successfully, determine Claude evidence from an existing `.claude/` directory or root `CLAUDE.md` as part of the separate final bootstrap and link phase. Establish the root Claude pointer on initial setup when evidence exists. A shared async link operation is called after successful init and update, including a successful no-op update, to create missing relative links for installed Specle-managed skills. Inspect installed managed skills rather than linking unmanaged content. Preserve existing destinations, including dangling links, and skip link creation when `.claude` or `.claude/skills` is a symlink. Keep update preview read-only and do not run the link operation after a declined preflight.

Keep bootstrap and Claude link handling separate from, and after, the managed installation or update; a failed installation does not start bootstrap. Report bootstrap errors without rolling back the completed installation. Preserve existing distribution conflict rules, including force behaviour for managed files, while never replacing existing instruction documents or symlinks. When updating a symlinked instruction file, preserve the link and its target; preserve the permissions of existing files. Reconcile installed and blueprint onboarding guidance and documentation with the new bootstrap.

## Data and errors

The instruction documents remain user-owned Markdown; no new schema or configuration is required. Recognise affirmative directions rather than bare mentions, including Markdown comments, fenced examples, questions and negative or historical references; append missing directions idempotently. Behavioural tests must demonstrate that affirmative guidance is present rather than relying solely on an incidental mention. Use the packaged blueprint for a missing shared entrypoint. Ensure its onboarding instruction explicitly directs the agent to prompt the user; detecting an instruction to run onboarding alone is insufficient. Report decoding failures as clear bootstrap errors without modifying the unreadable file. Recognise a Markdown closing fence only when its marker is followed by whitespace. If missing instructions would be appended inside an unclosed Markdown fence or HTML comment, report a clear error and preserve the existing document. Use async filesystem operations and surface read, write and link failures as clear installation errors. Avoid claiming success after a failed operation; retain unrelated content and existing destinations.

## Verification

Test visible outcomes for fresh and existing files, partial and repeated setup, absent project guidance, both Claude indicators and neither, pre-existing destinations and symlinked parent directories, error reporting, init and update including no-op, dry-run and declined update. Run the project quality gates and Specle validation.
