# Refactor common workflows

## Problem

Specle's user-facing skills repeat procedures and coordination instructions. When a procedure changes, every copy must be found and updated, and copies can diverge. Skills should remain discoverable entry points while reusable procedures have a single authoritative definition that agents can locate and follow.

Current skills repeatedly direct agents to resolve shared control paths and use bounded short-operation locks. These are candidates for investigation, not a predetermined list: distinguish genuinely common procedures from rules already owned by policies and from task-specific skill behavior.

## Intended outcome

Establish Specle-managed workflow documents for suitable shared procedures, a managed `workflows.md` policy explaining how agents find and read them, and references from applicable skills. Workflows centralise reusable steps and their failure and stop conditions; repeated rules, invariants and other suitable shared prose are distilled into policies; skills remain the user-facing entry points that orchestrate work.

Package the workflows and policy as blueprints and extend the existing CLI initialization, update, inventory and validation behavior to distribute and check them while protecting project-owned content. Investigate actual repetition across installed `.agents/` guidance and packaged blueprints before deciding which procedures to extract.

## Scope and boundaries

- Audit common idioms and select useful extractions using repository evidence; resolving the shared control directory is one candidate, not a required fixed inventory.
- Define the workflow reference convention, its resolution relative to managed guidance, the managed document front matter and lifecycle, and the handling of missing or broken references during design.
- Treat logical references as a Specle convention interpreted by agents, not as a built-in Codex resource resolver. A reference such as `workflow: resolve-control-directory` and resolution relative to the policy are examples to evaluate, not settled syntax or paths.
- Update managed skills, workflow and policy blueprints, installed guidance, and relevant CLI initialization, update, inventory and validation paths consistently.
- Preserve skill discovery, existing behavior and lifecycle ownership, project-owned files, local customizations, version and conflict handling, and release-time managed-version conventions.
- `fix-specle-update` addresses self-updating an installed CLI before its ordinary deployment update. This change addresses distribution and resolution of managed workflows. Their update surfaces overlap but neither is a prerequisite of the other.
- This definition does not select or activate the change, create a task plan, or implement the proposed workflows.

## Open design questions

Determine the logical reference syntax and directory layout; which common procedures merit extraction; how managed workflow front matter and ownership are represented; and how inventory, validation and update report missing references and protect project-owned or customized files. Establish compatibility for existing installations without assuming a built-in agent resolver.

## Verification direction

Exercise workflow reference discovery and resolution, managed and project-owned document handling, missing and broken references, initialization and update including previews and conflict handling, and representative refactored skills. Verify installed and packaged guidance remain consistent and existing user-facing behavior is preserved. Use the project quality gates and meaningful guidance checks appropriate to the final design.
