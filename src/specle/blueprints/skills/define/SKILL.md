---
specle_managed: true
specle_version: "1.0.0"
name: define
specle_group: Planning
description: >-
  Create or refine evidence-led, unselected changes for supported work kinds.
usage: >-
  Use `define [<type>] <slug>` to define work without activating or commencing it.
lifecycle:
  creates:
    - defined
---

# Define a change

Use the `control-directory` workflow before accessing Specle records. Use the `capability-snapshot` workflow when reading capability records, distinguishing confirmed content from pending sections.

Use `define [<type>] <slug>`, where `<type>` is `feature`, `tooling`, `chore`, `bugfix`, `refactor`, `spike`, `release`, or `docs`. When no type is supplied, classify the primary intent as `feature`, `tooling`, or `chore`; use `feature` if the classification is ambiguous. Create or refine an evidence-led definition without selecting or commencing it. Preserve an explicitly supplied slug and kind.

Use `specle project current` to resolve the current project by default. When the user explicitly identifies another registered project, use `specle project list` to find it and its checkout locations, then read the target project's applicable guidance and conventions from an available, unambiguous checkout before creating the definition. If the project or necessary guidance cannot be resolved unambiguously, report the missing context and stop. Set `project` to the target project name, retain global collision checks across active and archived changes, and do not select the definition, change either worktree's selectors, or otherwise mutate the target checkout. No target session is required. The cross-project exception permits creating a new definition only; before refining an existing definition, use `specle project check` and stop on foreign or unresolved ownership.

Use the `change-names` workflow. A new slug SHOULD be verb-led, for example `add-`, `create-`, or `refactor-`, but this is a recommendation rather than a validity requirement.

## Short operation locks

Use `--changes --archive` for the bounded active and archived inventory snapshot when checking for overlaps; release before discussing the results. For creation, lock the new change with `--archive`, then reread both exact active and archived paths before creating it. Lock the existing target and any related change records together for bounded refinement or other updates, and use `--capability` when snapshotting current capabilities. Use the `operation-locks` workflow.

## Change independence

Apply the change-independence rules in the lifecycle policy. Make any permitted dependency visible in the affected change artifacts and context.

## Workflow

Before creating or recording lifecycle state, consult this skill's `lifecycle` frontmatter declaration.

1. Read the request, `.agents/policies/*.md`, relevant steering and project guidance, and available repository evidence: current `.specle/capability/` records, code, tests, documentation, configuration, and active and archived changes. When the user explicitly names an existing change, also read its `status.json` and existing definition artifacts.
2. Separate established current behaviour, the requested outcome, affected boundaries, and implementation details that remain undecided. Check whether existing work already covers or partially overlaps the request. If it fully covers the request, report the evidence and stop without creating a duplicate change. For partial overlap, explain the boundary rather than silently duplicating, absorbing, or constraining either change.
3. Identify material uncertainty: a question whose answer would change scope, observable behaviour, compatibility, acceptance criteria, or change type. Ask focused questions only for that uncertainty, stating the decision each question unblocks and an evidence-based default when available. Do not ask for facts the evidence establishes.
4. Infer minor details only when they do not materially alter the request. Record them as assumptions or boundaries in the change artifacts.
5. For a normal change, draft substantive `requirements.md` and `story.md`: explain the problem, expected behaviour, affected boundaries, and testable acceptance criteria. For a bugfix, write a concise `story.md` describing the defect, expected and actual behaviour, reproduction when inferable, likely cause and fix approach, and regression evidence to establish. For a refactor, describe the current and target state, behavioural invariants, baseline evidence to establish, and approach. For a spike, write a readable `story.md` stating the question to answer, or the discovery or clarification objective when there is no question; its scope, assumptions, any hypothesis to test, and likely risks. Preserve relevant evidence, assumptions and unresolved material questions.
6. Use the explicitly supplied slug, or select a concise 2–4 word slug when the request does not supply one, and inspect the matching active and archived paths. If neither exists, create a new definition. If the exact active change exists, it may be refined only when its kind matches the requested kind, its status is `defined`, it has not been activated, and `.specle/current-change` does not select it. Stop for an archived, activated, selected, mismatched-kind, or non-`defined` matching change; direct the user to its applicable lifecycle owner instead.
7. For a new definition, create the ignored sibling directory `.specle/changes/.<change-slug>.tmp`. If it already exists from an interrupted attempt, inspect and reuse its artifacts without discarding user work. Write its `story.md`; add `requirements.md` and `acceptance.md` for a normal change, release, or docs change. Distil the requirements into concise, initially unchecked acceptance scenarios using the format below. For a bugfix, refactor, or release, also create the initial `tasks.md` as specified below. For an eligible existing definition, revise its applicable definition artifacts in place using the requested adjustments and current repository evidence; preserve unrelated existing work. Keep an existing `acceptance.md` aligned with revised requirements; do not retrofit one to an existing change.
8. For a new definition, add versioned `status.json` with `"$schema": "specle://schemas/change-status/1.0"`, `kind` set to the selected or inferred type, `status: "defined"`, `created_at` set to current Unix seconds as a JSON number, `activated_at: null`, empty progress, verification/review both `not-run` (or both `not-applicable` for a spike), `delivery: null`, and empty `relationships` and `dependencies`. For every new change, include `project` as the owning registered project name, including an explicitly requested target project. In a project-owned control plane, an existing change may omit `project` and implies the current project; populate it before transferring the change into a multi-project control plane. For an existing definition, preserve its lifecycle state, `created_at`, and all other durable fields; update only `updated_at`. In either case, do not select it in `.specle/current-change`, register it in `.specle/current-sidecars`, establish concurrent-delivery links, advance it to `planned`, or commence implementation. Create an initial task plan for a bugfix, refactor, or release; primary-change task planning remains a later stage and docs need no detailed plan. Later named activation prepares missing prerequisites and begins the appropriate workflow. A spike has no task plan; its findings and outcome are produced during investigation, not definition.
9. For a new definition, write `status.json` in the temporary directory and verify all required artifacts are complete. Under the creation locks, reread the final active and archived paths; if either exists, stop without replacing it. Rename the temporary directory to the final active change path only when it is complete and the path is available. After either creating or refining a spike, release the relevant locks and invoke `estimate <change-name>`.
10. Present a concise definition summary covering the problem, intended outcome, scope, boundaries, assumptions or unresolved material questions, and verification direction. State whether the change was newly defined or refined. Neither outcome requires confirmation or implies that the user must activate it next.

If the user identifies a spike as the source of this change, record the spike’s stable name in the new change. If the spike remains active and its findings exist, also record the resulting change’s stable name in `outcome_change`; never rewrite an archived spike.

Do not replace an unfinished local selection in `.specle/current-change`.

## Acceptance scenarios

Each entry in `acceptance.md` uses this checklist format and describes an observable outcome distilled from `requirements.md`:

```markdown
- [ ] **Scenario**: <description>
  - **Given**: <fact>
  - **When**: <event or condition>
  - **Then**: <result>
```

## Release and documentation definitions

Use the `release-configuration` workflow for a release.

A `release` has `story.md`, minimal `requirements.md`, and `tasks.md` recording the applicable release activities. Consult project release configuration for version locations, changelogs, delivery and CI. If a project-local release skill exists, reference it in the release change as a potentially more comprehensive procedure. After activation, applicable activities may be handed off to that skill without recursively creating a new release. A local release skill is not required. Do not create a capability proposal solely for a release.

A `docs` change has `story.md` and `requirements.md` describing the requested outcomes and any useful documentation focus. It does not require a detailed task plan. Document validation and readability follow the project's applicable guidance.

## Bugfix definition and initial plan

Describe the defect, actual and expected behaviour, steps to reproduce when inferable, likely root cause and fix approach, and regression evidence to establish. Create a test-first `tasks.md` that reproduces the defect with a failing test, implements the fix, and runs the regression and relevant existing tests. A bugfix without regression evidence is incomplete; definition does not execute these tasks.

## Refactor definition and initial plan

Describe the current and target state, behaviour-preserving invariants, baseline or characterisation evidence to establish, and restructuring approach. Create an incremental `tasks.md` that establishes the baseline, records invariants, makes small cohesive changes and runs focused checks for each cycle before the project quality gates. Do not intentionally change observable behaviour or add features; use a normal change if that becomes necessary. Definition does not execute these tasks.

## Next

- `activate <change-name>` — explicitly commence the defined change.
