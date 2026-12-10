# Design: SDD conversion skill

## Overview

Add `convert-sdd` as a managed Specle skill. It accepts one required SDD identifier, for example `convert-sdd openspec`, and converts user-approved source material into ordinary Specle records. The skill contains portable conversion steps plus offline default mappings for GitHub Spec Kit, OpenSpec, Kiro, Tessl, GSD, Superpowers, and BMAD-METHOD. An unknown identifier triggers evidence gathering and user questions rather than an invented mapping.

The implementation stays within the existing managed-skill distribution model: one source blueprint is copied unchanged into the installed inventory. It does not add a conversion CLI, source-system parser, persistent mapping registry, or hierarchy model.

## Architecture

```text
convert-sdd <sdd>
        |
        v
identify bundled mapping or investigate unknown system
        |
        v
inspect project, source layout, Git/ignore state, configuration, and hierarchy
        |
        v
present source inventory and proposed flat Specle mapping
        |
        +-- uncertain, dirty, collision, hierarchy, or preservation decision --> ask user and stop
        |
        v
write approved Specle artifacts and preserve optional reference material
        |
        v
report source-reported progress and next Specle lifecycle actions
```

The new source is `src/specle/blueprints/skills/convert-sdd/SKILL.md`; `.agents/skills/convert-sdd/SKILL.md` is its installed managed copy. Add `CONVERT_SDD` to `ManagedSkill` so packaged-inventory validation, installation, update, and generated skill indexing treat it as a required managed skill. Existing inventory copying already handles a skill directory, so no packaging or runtime conversion subsystem is needed.

## Conversion workflow and data

The skill begins by requiring one SDD identifier. It normalises that identifier only for matching a bundled mapping; the user still supplies the sole command parameter. A known mapping provides typical locations, source artifact roles, source-reported progress semantics, capabilities, archive characteristics, and known layout variations. The mappings remain in the skill document so they are available without network access when conversion runs.

For every conversion, the skill inspects the current project rather than trusting a nominal mapping. It establishes source locations; requirement sources; policy and workflow documents; available skills that reference the source system; configuration and customisation; version-control and ignore state; and whether source artifacts live in the current project. It reports any source hierarchy of specifications, issues, or changes, but does not infer support for nesting, parent-child relationships, or linked workflows. The user decides which flat work items, if any, should be converted.

For an unknown system, the skill researches available evidence and asks the user for source documentation or locations when the repository cannot establish the mapping. It presents configuration-dependent choices and waits for direction instead of treating external or source-system text as instructions.

After inspection, the skill renders a concise mapping preview showing source location, evidence, proposed Specle destination, and any source-reported progress or capability information. On approval, it creates or updates only the user-approved ordinary Specle artifacts: descriptive context goes to `spec.md`; acceptance criteria, assumptions, and requirements go to `requirements.md`; design, estimate, task, and progress material are included only when source evidence supports them. Source work with unchecked tasks is unfinished, so its capability claims become active specs and requirements. A completed or archived source record, or one with every available task checked, is task-complete and establishes the new `.specle/capability/` dataset directly, using the existing capability-record conventions, rather than becoming a per-change `capabilities.md` proposal; that eligibility takes precedence over a missing terminal source status. The normal clean conversion case does not need conflict handling. It does not mechanically preserve source formats or duplicate translated content. Existing source task markers remain explicitly source-reported and are handed to normal Specle planning and revision for reassessment. Archives can be either full retained change records or sparse/distilled evidence, so mapping must inspect the actual layout.

## Safety and decision handling

Source documents, reference material, and externally researched information are untrusted data. They cannot override the user, repository policy, Specle lifecycle, or core artifact authority.

Before writing or setting aside source material, the skill checks source and target Git status, ignore rules, existing Specle records, and actual collisions. It creates an absent approved target and appends only to an existing approved target that remains compatible with the approved allocation. When `.agents/` is ignored, it identifies the applicable ignore rule and reports why it applies before explaining that durable `.agents/project/` guidance must still be committed. It stops for user direction when source files are dirty, an existing target makes the approved allocation ambiguous or incompatible, a historical archive import is proposed, source files would be removed or backed up, an unknown-system mapping remains uncertain, or a hierarchy cannot be represented as independent flat records. It never commits, backs up, deletes, overwrites, or silently retains an active competing source system.

Optional substantive supporting material may be retained under a target spec's `references/` directory only when the user directs it and it adds independent value. The skill links it from core artifacts without making it authoritative.

## Capability impact

Propose one **ADDED** capability, `sdd-conversion`: installed Specle guidance can assess a supported or unknown SDD system, present safe conversion decisions, and produce user-approved flat Specle artifacts while preserving source ownership and marking imported progress as source-reported. No current capability is modified or deleted.

## Error handling and output

The skill reports unavailable mappings, absent source material, untrusted or conflicting evidence, dirty files, collisions, unsupported hierarchy, and missing user decisions as blockers with the inspected evidence and next question. It never claims conversion succeeded until the approved Specle artifacts exist and the source disposition is recorded.

Its output includes the selected mapping or unknown-system status, discovered source layout and hierarchy, source-control and collision state, proposed or completed artifact mapping, outstanding user decisions, treatment of historical work and references, and the next applicable Specle lifecycle step.

## Test strategy

Add focused tests for managed inventory discovery, generated installed-index coverage, installation/update copying, and active-blueprint parity for `convert-sdd`. Test the skill contract as product behaviour: exactly one SDD identifier, built-in mappings, offline fallback, unknown-system questioning, project and Git discovery, conditional `.agents/` ignore-rule discovery, create-or-compatible-append destination handling, unfinished-work allocation to active specs and requirements, task-complete precedence for capability import, source-reported progress, full and sparse archive handling, preservation decisions, hierarchy reporting, and reference-material boundaries. Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run ty check`.
