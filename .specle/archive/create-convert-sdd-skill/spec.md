# Create a reusable SDD conversion skill

## Problem and outcome

Projects using another specification-driven development system need a clear way to move their existing specifications and useful project knowledge into Specle. Provide a bundled `convert-sdd` skill with generic conversion guidance that can be adapted to multiple systems, plus researched guidance for GitHub Spec Kit, OpenSpec, Kiro, Tessl, GSD, Superpowers and BMAD-METHOD. During implementation, research and bundle default mappings for each system: where to find its usual source files, what each artifact contributes to Specle, and the relevant progress, capabilities and archive considerations. An agent must be able to use these mappings without web access at conversion time. Inspect the actual project because layouts and versions can vary; ask for clarification when the bundled guidance and local evidence do not establish a mapping. Useful ideas discovered during research may be proposed separately, but do not silently expand Specle's feature scope.

## Command and discovery

The skill takes exactly one required SDD identifier, such as `convert-sdd openspec`. When that identifier has no bundled mapping, the agent researches the SDD and asks the user where to find further information when necessary. It examines relevant configuration and customisation, explains any material conversion choices, and explores the actual project to establish document locations, how requirements are determined, applicable policies, workflow relationships, and skills that use the SDD.

Before converting, establish whether the source records are version controlled, whether they live in the current project, and whether they have a hierarchy of specifications, issues, or changes. Report that structure rather than assuming Specle supports it.

## Conversion scope

Consider all relevant source documents, prose and checklists, and allocate their substance to Specle artifacts according to purpose: descriptive context in `spec.md`, acceptance criteria, requirements and assumptions in `requirements.md`, and design, sizing, capabilities or progress records where supported by evidence. Multiple source documents can contribute to one destination and one source can inform several artifacts. Work with unchecked tasks is unfinished and its capability claims belong in active Specle specs and requirements, not the current capability dataset. A completed or archived source record, or one with every available task checked, is task-complete and eligible for current capabilities even without a terminal source status. Translate only completed or task-complete work into initial `.specle/capability/` records using the existing record conventions; OpenSpec's consolidated specs are an example of possible evidence. This is direct conversion support for a new Specle dataset, not a per-change capability proposal, so ordinary conversion does not need conflict handling. Do not preserve the old format mechanically or duplicate translated content.

Source task completion is **source-reported**, not independent verification. Retain useful task lists and clearly indicate that their progress and coverage need reassessment later during Specle's normal tasks/revision lifecycle. Do not move that reassessment earlier in the lifecycle or expand this change into epic/story decomposition.

Offer the user a choice about importing completed historical work into Specle archives. Source archives may retain full proposal, design, task, and specification artifacts, or may retain only distilled capability specifications and otherwise thin records: use what is meaningful for current capabilities, and do not fabricate historical change records or claim that unavailable proposal, design, progress or verification evidence exists.

## Existing-system and project safety

Specle must already be installed for the skill to run; preserve existing files and project guidance, including Specle init's existing preflight protections. Before conversion, inspect version-control and ignore state for the source system and Specle locations. If source files to be converted or set aside have uncommitted changes, stop immediately and ask the user for direction; committing, backing up or otherwise handling them is the user's choice. Do not overwrite them automatically. Create an absent approved target, and append only to an existing approved target when it remains compatible with the approved allocation; stop for user direction when it is ambiguous or incompatible.

Inventory source-system files that could remain after conversion, and any actual collisions. Present the inventory and ask the user how to handle it: remove, back up or let the user handle it. An ignored backup directory is acceptable and is not a competing active source. The user may leave files in place only if they do not influence or interfere with Specle; do not knowingly create ambiguity or support splitting one active specification system between Specle and the old system.

Specle requires `.specle/` project records to be version controlled except for exclusions chosen in its `.gitignore`; `.agents/` in version control is preferred but optional. If `.agents/` is ignored, discover why and explain that durable project guidance in `.agents/project/` must be committed because it is project policy and cannot be reconstructed reliably. Respect the user's control of ignore choices and do not change them silently.

## Reference material

Use the standard per-spec `references/` facility for optional substantive supporting material when it adds value; link to it from artifacts rather than importing historical documents just to repeat converted content.

## Boundaries and verification

The skill is a reusable conversion workflow, not a new multi-system hybrid or an epic/story implementation framework. Verify each supported source's mappings against current source-system evidence and representative layouts, including source-reported progress, capabilities, thin archives, user decisions, dirty files, ignore state, safe collision handling and optional reference material. Do not assume all systems support identical artifacts or history.
