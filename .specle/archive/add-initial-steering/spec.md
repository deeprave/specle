# Add initial steering

## Problem

`specle init` installs skills and policies but does not install the shared `.agents/AGENTS.md` entrypoint or establish a root `AGENTS.md` breadcrumb. Onboarding points the root file at that entrypoint without ensuring it exists. Consequently a fresh installation does not reliably direct agents to Specle's workflow, policies, steering or project guidance.

## Intended outcome

Establish the minimal project instruction chain during initial Specle setup. Create root `AGENTS.md` and `.agents/AGENTS.md` only when missing; an absent shared entrypoint may be created from the packaged blueprint. Ensure the root file directs agents to the shared entrypoint. Ensure the shared entrypoint tells agents to read the policies, project steering and project guidance, discover the installed `.agents/skills` and prompt the user to run onboarding when project guidance does not exist.

After managed installation succeeds, perform bootstrap and Claude handling as separate final tasks. When either file already exists, preserve its contents, symlinks and permissions, recognise actual directions rather than bare mentions, and add only missing instructions. Repeated setup must not duplicate the instructions. Do not overwrite or replace existing user documents. Preserve existing behaviour for skills, policies, index, and unmanaged content. When the target already contains either `.claude/` or a root `CLAUDE.md`, establish a Claude-readable project entrypoint that points to the same shared guidance, creating `CLAUDE.md` if absent and preserving existing user content when adding any missing pointer. Without either indicator, do not create or update Claude-specific files or links. Both `specle init` and `specle update` use a common function to create relative Claude skill links for installed Specle-managed skills when that evidence exists. Preserve existing destinations, and do not create links when `.claude` or `.claude/skills` is a symlink.

## Verification

Exercise fresh and existing project instruction files, partial guidance, idempotent repeated setup, preservation of existing content, onboarding guidance, and clear handling of file errors. Verify the instruction chain and skill links in the installed target, exercise both init and update, and ensure unrelated existing content remains intact.
