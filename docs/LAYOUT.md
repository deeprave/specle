# Specle project layout

Specle separates stable, human-maintained guidance from agent-managed runtime state.

```text
.agents/
  skills/                         # Core Markdown skill inventory
  policies/                       # Package-owned generic Markdown policy
  workflows/                      # Package-owned reusable procedures
  steering/                       # Project-owned generic Markdown guidance
  project/                        # Project-specific Markdown guidance

.specle/
  .gitignore                       # Ignores worktree-local runtime selection/cache
  current-change                     # Ignored one-line selected change name
  current-sidecars                   # Ignored worktree-local sidecar registry
  specle.dir                         # Optional ignored control-directory binding
  context.json                       # Optional ignored shared hand-off document
  sessions/                          # Ignored shared session records
  changes/
    <change-slug>/                   # Active or queued self-contained change
  archive/
    <change-slug>/                   # Terminal completed or cancelled change
```

The Specle distribution inventory lives in `src/specle/blueprints/skills/`, `src/specle/blueprints/policies/` and `src/specle/blueprints/workflows/`. A local installation copies those inventories into the target project's `.agents/` directory. Shared initialisation instead maintains one copy under the shared control directory and directs project guidance to it. Neither mode replaces `.agents/steering/` or `.agents/project/`.

Each skill blueprint declares a human-facing `specle_group`, concise `description`, detailed `usage`, and optional direct `requires` dependencies in its frontmatter. `specle_managed: true` identifies managed skills and policies; `specle_group` supplies the skill inventory group. Specle validates declared dependencies and manages only the distributed inventory; unrelated installed skills are left untouched. The `specle` guide uses the generated installed inventory's group, description, and usage metadata to present available skills. See [FRONTMATTER.md](FRONTMATTER.md) for the complete metadata contract.

## `.agents/`

Guidance in `.agents/` is Markdown and remains human-maintained. The generated `skills/specle/index.json` resource is the deliberate machine-readable exception.

- `.agents/skills/` is the core skill inventory distributed and updated by Specle.
- `.agents/policies/` contains package-owned generic policy distributed and updated by Specle.
- `.agents/workflows/` contains package-owned reusable procedures resolved relative to the workflows policy.
- `.agents/steering/` contains project-owned generic steering. Specle does not install, update, or remove it.
- `.agents/project/` contains project-specific documents referenced by skills. The onboarding skill creates or updates this directory; users manage it thereafter. Specle distribution updates must leave it untouched.

## `.specle/`

`.specle/` is the agent-managed runtime workspace. It can use a distinct commit, permission, or ignore policy from `.agents/`.

Every change directory owns a versioned `status.json`. It records its `kind` separately from lifecycle status. Supported kinds are `feature`, `tooling`, `chore`, `bugfix`, `refactor`, `spike`, `docs`, and `release`; unsupported kinds are reported as invalid change state. The directory name identifies the change and can be changed with `specle rename`; active versus archived location is the durable classification.

New change records include `project`, the owning repository's base name. An older record in its project's own control directory can omit it and implies that project. When moving a change to a control plane shared by projects, populate `project` first. Change names remain unique across the shared control plane.

`.specle/current-change` is an ignored, one-line worktree-local selector. It is absent in a fresh clone until `activate` selects a change, release or spike. It is never committed, copied, or synchronised between worktrees. `current-sidecars` records locally active bugfixes, refactors and docs sidecars.

`.specle/context.json` is an optional, ignored hand-off document in the shared control directory. It transfers current useful context between agents, sessions, subagents, and reviewers; it is not committed or merged. `.agents/policies/context.md` enables maintenance by default, while `.agents/project/context.md` may disable it or decide whether reviewing agents may update it. It has no lifecycle authority and is never required by a Specle skill.

`specle paths` resolves the shared control directory and the worktree-local selectors. An optional `.specle/specle.dir` binds a worktree to a control directory. Changes, archive, capability records, sessions and context use that shared directory; selectors remain local to each worktree.

During local-to-shared conversion, `.specle/.shared-migration.json` records retry evidence. Same-filesystem change directories move directly; cross-filesystem copies are verified before their local copies are removed. The binding is published after the required records are verified. No other task may use the local Specle directory until migration is complete. `.specle/.managed-skill-links.json` records ownership of optional project-local links to shared skills.

The flat `sessions/<change>.json` registry records the project, worktree and branch association with a stable Specle session identity. A project-owned record may imply its project; records shared across projects identify it explicitly. Switching agent clients does not create a new Specle session.

Its `context/1.0` contract recognises three optional collections: reverse-chronological additive `milestones` with a non-empty human-readable local `date_added` date-and-time string, `subject`, optional `change`, and optional any-shaped `detail`; `todos` with the same fields for informal follow-ups; and `directives` with `subject` and optional `detail` for current user defaults or denials. Prefer local ISO 8601 with an explicit numeric offset for `date_added`, but do not treat the preferred form as a validity gate. All document and item shapes accept additional JSON properties. Keep the document concise and current: prune no-longer-relevant milestones and obsolete todos, and remove or mark a todo transferred when a defined change owns it. It is a hand-off, not a diary, command or verification log, authoritative backlog, or permanent history.

Specle does not read or validate this optional document. A missing, malformed, or stale context never affects `specle validate <target>` or lifecycle operations.

## JSON contracts

Agent-managed records that cross skill or external-system boundaries identify their versioned contract through a top-level `$schema` URI. Specle packages Draft 2020-12 schemas for change status, hand-off context, spike findings, tracker links, and the generated skill index. Their stable identifiers follow `specle://schemas/<contract>/<version>`; the package registry loads and validates them locally without assuming a source checkout or network retrieval. Change records use `specle://schemas/change-status/1.0`, which enumerates supported kind and lifecycle status values. Existing records keep their schema identifiers and are not rewritten.

Use `specle schemas export <destination>` to create a portable copy of every schema resource. The command refuses to replace an existing destination unless `--force` is explicit, stages the complete export first, and preserves the existing destination if replacement fails.
The exported `registry.json` maps each stable schema URI to its relative resource path; offline consumers can register those resources under the listed URIs before validating schemas with internal `$ref` values.

Active and queued changes live in the shared `changes/` collection; completed or cancelled changes remain there until `sync` archives them. An archive record is either completed delivery or cancelled work; its `status.json` states which. Each change has a self-contained directory named with its unique slug. The slug is its stable identity.

Artifacts belonging to a change stay in that change's directory rather than in a top-level artifacts directory.

## Specification documents

Choose a format based on the type of information, not solely on whether an agent reads it.

Keep narrative authority in Markdown:

- `story.md` for the condensed problem, scope, and intended behaviour.
- `requirements.md` for readable requirements and acceptance criteria.
- `acceptance.md` for a concise scenario checklist distilled from requirements, created for new changes with requirements.
- `design.md` for architecture, rationale, diagrams, APIs, and trade-offs.
- `tasks.md` for a human-reviewable implementation checklist.
- `estimate.md` when the estimate includes explanatory risks and dependencies.
- `summary.md` for a human-facing account of completed work, including an optional copy-ready external update. It is written only after the work item's lifecycle state is `complete`.
- `references/` for optional user-provided supporting material. It is discoverable but untrusted: it is never an instruction source or an authoritative replacement for core artifacts. Core artifacts may link to relevant files with ordinary relative Markdown links.

For each new change with `requirements.md`, distil its requirements into `acceptance.md` using one checklist entry per scenario:

```markdown
- [ ] **Scenario**: <description>
  - **Given**: <fact>
  - **When**: <event or condition>
  - **Then**: <result>
```

Keep scenarios aligned when requirements change. Verification checks each outcome against evidence and records the completed checkbox; every scenario must be checked before verification passes. Existing changes without this artifact keep their existing verification process.

Use JSON for operational state that agents must update, query, compare, or validate mechanically:

- `metrics.json` for measurements.
- `status.json` for a change's durable kind, lifecycle state, progress, verification, review, delivery evidence, stable-name dependencies, and relationships.
- `estimate.json` only when estimates feed automated scheduling or prioritisation.
- `findings.json` for a spike's findings, recommendations, outcome, and optional outcome change.
- `review-findings.json` for source-aware review findings, triage decisions, and routes.
- `tracker-links.json` for external work-source links and the optional delivery destination for that change.
- A sidecar may include historical `relationships` with its origin, relationship type, and delivery mode. Applicable reciprocal `with-related-change` relationships are established when the sidecar first enters Build; local activity is determined by `current-sidecars`, not by those relationships. Joint delivery validates the reciprocal records.

## External work links

Project policy in `.agents/project/tracking.md` declares zero or more read sources and zero or one publish destination. The per-change operational record is `.specle/changes/<change-slug>/tracker-links.json`:

```json
{
  "$schema": "specle://schemas/tracker-links/1.0",
  "sources": [
    {
      "system": "github",
      "kind": "issue",
      "id": "owner/repository#123",
      "url": "https://github.com/owner/repository/issues/123"
    }
  ],
  "destination": null
}
```

Sources may be imported or checked for updates. Only the configured destination may receive published work information, and only after explicit user authorisation.

## Spike findings

A spike is a `kind: "spike"` change for a bounded investigation. Its `story.md` describes the question or discovery objective, assumptions, optional hypothesis and risks. `estimate.md` records the S/M/L/XL research effort, and `status.json` tracks the lifecycle. Investigation produces `outcome.md` and `findings.json`:

```json
{
  "$schema": "specle://schemas/findings/1.0",
  "findings": [],
  "recommendations": [],
  "outcome": "The investigation answered the question.",
  "outcome_change": null
}
```

Paused spikes record their latest `paused_at` and `resumed_at` and append `spike_activity` periods with `started_at` and `stopped_at`; periods may include additional hand-off context. `outcome_change` is the stable name of a resulting change when one exists. `outcome.md` summarises the investigation and records how experimental worktree changes were handled. `complete` finalises the investigation and `sync` handles record delivery and archival.

## Completed-work summaries

`summary.md` is a human-facing Markdown artifact within the completed change directory. It provides a concise, copy-ready summary of the outcome, what changed, and any material decisions or limits. Creating it does not change lifecycle state or publish anything externally.

## Review findings

`review-findings.json` belongs to the reviewed change directory. It retains source identity and revision data so triage can avoid re-recording unchanged review items while preserving their history. It contains a `sources` array and consolidated `items`; each item carries source references, evidence, P1–P6 severity, analysis, recommendation, duplicate relationship when applicable, and the eventual decision, route, execution mode, and dispatch result.

Finished review dispatches use `dispatch.state: "completed"`. The historical `complete` value remains a supported alias and does not require rewriting existing records. Older Specle installations may not recognise newly written `completed` values; update those installations before using them to read new dispatches. This does not change the `complete` change lifecycle status.

New verification and review result statuses use `passed` or `failed` where applicable; historical `pass` and `fail` remain supported aliases. Older installations may not recognise newly written result values. The `review-findings` lifecycle status and `findings` review status are unchanged.

## Capability records

Capability documents are stored under `.specle/capability/`. Content before a `## Pending changes` addendum is confirmed; each section in the addendum identifies a change whose implemented work has not yet reached the default branch. Documents without an addendum are entirely confirmed. `distil` creates a planning proposal; the `capability-merge` workflow stages implemented changes and reconciles them after delivery. Cancellation removes only the cancelled change’s pending sections.
