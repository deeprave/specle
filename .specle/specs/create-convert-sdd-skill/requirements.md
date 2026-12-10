# Requirements: Convert existing SDD systems to Specle

## Scope and source interpretation

1. Provide a bundled `convert-sdd` skill with generic, reusable instructions for converting existing specification systems to Specle.
2. The skill SHALL take exactly one required SDD identifier parameter, for example `convert-sdd openspec`.
3. Research and bundle system-specific default mappings for GitHub Spec Kit, OpenSpec, Kiro, Tessl, GSD, Superpowers and BMAD-METHOD. For each, the guidance SHALL identify usual source locations and artifacts, how their content maps into appropriate Specle artifacts, and evidence-backed progress, capabilities and archive considerations where applicable.
4. The bundled mappings SHALL be usable without web access during conversion. They SHALL guide the agent to inspect the actual project for layout or version differences and ask the user when local evidence and the mapping do not establish what to convert; do not claim unsupported source features.
5. For an unknown SDD identifier, investigate the system and project before conversion. Ask the user for information sources when needed, examine relevant configuration and customisation, and explain any material conversion choices they create.
6. Before mapping source artifacts, explore the project to establish document locations, how requirements are determined, project policies, workflow relationships, and which available skills use the SDD. Establish whether source records are version controlled, whether they reside in the current project, and whether the system has a hierarchy of specifications, issues, or changes. Report hierarchy rather than implying that Specle supports nested or linked source structures.
7. Consider all relevant source documents, prose and checklists, and allocate their substantive content to appropriate Specle artifacts, including spec, requirements and assumptions, design, sizing, capabilities and progress when available. Avoid duplicating translated content.
8. Import relevant current capabilities or consolidated specifications where the source supports them into the initial `.specle/capability/` dataset, preserving their effect on future project decisions. This is direct conversion support, not a per-change capability proposal; the normal conversion case establishes a new Specle dataset and does not require conflict handling.
9. Treat imported task completion and progress as source-reported, clearly flagging their need for later verification and requirement-coverage reassessment in Specle's existing tasks/revision lifecycle. Do not claim that source checkboxes prove completion.
10. Offer the user an explicit choice about importing completed history. Where source archives are distilled or sparse, use supported capability information and omit or clearly qualify unsupported historical details; do not invent changes, design, rationale, progress or verification.

## Preservation and user decisions

11. Inventory relevant source-system files, collisions, version-control state and ignore rules before conversion. If source files to be converted or set aside have uncommitted changes, stop before conversion and ask the user how to handle them. Do not silently overwrite, remove, commit or back up user files.
12. Present the source-system files that need to be set aside and obtain the user's choice to remove them, back them up or handle them personally. An ignored backup is acceptable. The user may leave files in place only where they do not influence or interfere with Specle; the workflow SHALL NOT establish competing active specification sources or support a split hybrid conversion.
13. Preserve existing Specle and project files and respect existing init preflight and collision handling. Do not assume that converting a project authorises replacing project guidance or existing Specle data.
14. Explain that `.specle/` durable project records must be version controlled subject to the project's chosen `.specle/.gitignore`; `.agents/` is preferred in version control. If `.agents/` is ignored, discover the reason and explain the requirement to commit `.agents/project/` durable project guidance. Do not silently change ignore rules.
15. User decisions, including historical import and handling source files, SHALL be requested and actually received before dependent actions; defaults or elapsed time are not consent.

## Reference documents and boundaries

16. Optionally use the standard per-spec `references/` facility for substantive source material that remains useful independently; link to it rather than duplicating its content in core artifacts or preserving historical documents merely for their own sake.
17. Do not introduce epic/story decomposition, cross-system hybrid operation, or unrelated Specle improvements as part of conversion. Interesting discoveries may be proposed separately.
18. Validate the guidance using representative source layouts and user-directed decisions, including dirty files, existing Specle content, ignore rules, capabilities, progress, sparse and fully retained archives, and optional references.
