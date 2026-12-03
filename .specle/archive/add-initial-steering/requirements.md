# Requirements: Add initial steering

## Problem

A fresh Specle installation has reusable skills and policies but no installed shared entrypoint and no root instruction breadcrumb. The onboarding skill can add a root pointer to a shared entrypoint which `init` does not currently create. Agents that do not automatically inspect `.agents/` need a discoverable instruction chain.

## Intended outcome

Initial setup establishes the root and shared instruction documents without replacing project-owned content, so agents can reach the Specle workflow and its policies, steering, project guidance and skills.

## Scope and boundaries

- Include initial steering in Specle project setup, alongside its existing managed skill and policy installation. Reconcile the `init` and onboarding documentation and instructions with the actual bootstrap behaviour.
- Create the project-root `AGENTS.md` if missing, and ensure it contains a clear pointer to `.agents/AGENTS.md`.
- Create `.agents/AGENTS.md` if missing; the packaged blueprint may provide its initial content. Ensure it directs agents to applicable `.agents/policies/`, `.agents/steering/`, `.agents/project/` guidance, and `.agents/skills/`.
- When project guidance is absent, instruct the agent to prompt the user to run `onboard` rather than inventing project facts.
- Only when the target already contains `.claude/` or a root `CLAUDE.md`, establish a Claude-readable root `CLAUDE.md` entrypoint pointing to `.agents/AGENTS.md`; create it if absent and otherwise add the missing direction without replacing existing content. Evaluate this evidence before making Claude-specific changes. Without either indicator, do not create or update Claude-specific files or skill links.
- Share one Claude skill-link function between `specle init` and `specle update`. With Claude-use evidence, link each installed Specle-managed skill as `.claude/skills/<name>` to `../../.agents/skills/<name>`. Create only absent destinations; preserve existing content and skip link creation if `.claude` or `.claude/skills` is a symlink.
- Preserve existing instructions and user-authored content in either file. For an existing file, add only missing required instructions; do not replace the document or disturb unrelated content. Repeated runs must be idempotent.
- Do not silently overwrite, delete or replace existing instruction documents, including symlinks, or alter existing file permissions, including under force. Recognise actual guidance rather than bare mentions; report unreadable or invalidly encoded documents clearly. Surface filesystem failures rather than claiming setup succeeded.
- Complete managed installation first; perform bootstrap and Claude handling as separate final tasks. A bootstrap failure does not roll back a successful installation.
- Preserve the existing selected spec and unrelated worktree state. This definition does not authorise activating another change or changing schema/API versions.

## Acceptance criteria

1. WHEN a project has no root `AGENTS.md`, initial setup SHALL create one containing a pointer to `.agents/AGENTS.md`.
2. WHEN a root `AGENTS.md` already exists, initial setup SHALL preserve its existing content and add the pointer only if the required direction is absent.
3. WHEN `.agents/AGENTS.md` is absent, initial setup SHALL create it with the required Specle entrypoint instructions.
4. WHEN `.agents/AGENTS.md` already exists, initial setup SHALL retain its existing content and add only missing required directions.
5. THE shared entrypoint SHALL direct agents to applicable policies, steering, project guidance and installed skills, and SHALL prompt the user to run `onboard` when the project guidance is absent.
6. Repeating setup SHALL NOT duplicate the added directions or replace existing instruction documents.
7. THE setup SHALL preserve unrelated files and existing managed/unmanaged installation behaviour except for the explicitly requested bootstrap.
8. THE user SHALL receive a clear error if an instruction file cannot be safely read or written.
9. WHEN `.claude/` or root `CLAUDE.md` already exists, initial setup SHALL establish a Claude-readable project entrypoint to the shared guidance, preserving existing content and avoiding duplicate pointers.
10. WHEN neither `.claude/` nor root `CLAUDE.md` exists, init and update SHALL not create or update Claude-specific instruction files or skill links.
11. WHEN Claude-use evidence exists, init and update SHALL use a common function to establish relative links for installed Specle-managed skills without replacing existing destinations or traversing a symlinked `.claude` or `.claude/skills` directory.

## Verification direction

Use outcome-focused tests on fresh and existing target directories, including both init and update, either Claude-use indicator and neither indicator, symlinked parent directories, existing link destinations, partial instruction content, repeated setup, preserved user text, no project guidance, and filesystem failures. Confirm agent-visible instructions lead from the relevant project entrypoint through `.agents/AGENTS.md` to the installed guidance.
