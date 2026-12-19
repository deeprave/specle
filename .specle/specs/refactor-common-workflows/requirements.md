# Requirements: Common managed workflows

## Requirement 1: Identify reusable procedures

1. Investigate current installed and packaged skills and policies for repeated procedural idioms and select suitable shared workflows based on evidence.
2. Consider shared control-directory resolution as one candidate without assuming it or any other fixed list is the final extraction set.
3. Preserve task-specific decisions, stop conditions, lifecycle transitions, reservation boundaries and short-lock semantics when extracting procedures.
4. Distil repeated rules, invariants and other suitable shared prose into managed policies, while centralising reusable procedures and their failure or stop conditions in managed workflows. Skills remain discoverable user-facing entry points and reference the applicable policies and workflows.

## Requirement 2: Define and resolve managed workflows

1. Provide reusable workflow documents with appropriate Specle-managed front matter and packaged blueprint counterparts.
2. Provide a managed `workflows.md` policy that explains how an agent locates and reads a referenced workflow before performing it.
3. Establish a clear logical-reference convention and resolution location in design; the convention SHALL work as ordinary agent-interpreted guidance and SHALL NOT depend on a built-in Codex resource resolver.
4. Refactor applicable managed skills to reference the selected workflows consistently while retaining their public entry points and intended behavior.
5. Missing, malformed or unresolved managed workflow references SHALL be reported clearly by appropriate inventory or validation behavior; the design SHALL define diagnostics and their applicable scope.

## Requirement 3: Distribute and protect managed documents

1. `specle init` SHALL install the managed workflow policy and workflow documents from packaged blueprints alongside managed skills and policies.
2. `specle update` SHALL discover and handle managed workflow additions and changes consistently with its version, preview, conflict, confirmation and force semantics.
3. Initialization, update and validation SHALL preserve project-owned workflows, policies and local customizations according to established ownership and conflict behavior; do not silently overwrite or remove them.
4. Inventory and package validation SHALL account for managed workflows and their references, with installed and packaged guidance remaining consistent.
5. Managed document versions SHALL follow the established release-time versioning workflow.

## Requirement 4: Preserve independence and observable behavior

1. Existing skill entry points, lifecycle behavior, selection, reservation and locking contracts SHALL remain intact unless a separately accepted decision changes them.
2. Existing supported initialization and update behavior SHALL remain valid, including explicit targets, dry-run and conflict handling.
3. Do not introduce a dependency on `fix-specle-update`: its CLI self-update preflight and this change's managed-document distribution are independent despite touching the same update command.

## Verification direction

Check representative extracted procedures and their referencing skills, managed front matter and resolution, missing or broken references, initialization and update of packaged workflows, project-owned and locally modified content, dry-run and conflict paths, and existing supported lifecycle behavior. Run relevant project validation and quality gates; choose tests that demonstrate meaningful contracts rather than incidental wording.
