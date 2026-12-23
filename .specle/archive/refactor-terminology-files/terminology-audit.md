# Terminology audit and decision table

The initial search identified 69 files under installed guidance, blueprints, documentation, CLI and tests containing the current active collection, commands or overview name. This is a starting inventory; inspect each role before changing it.

| Current use | Role and agreed direction | Affected areas |
| --- | --- | --- |
| Spec as a work item | Change; retain identifiers and slugs | Skills, workflows, policies, CLI output, docs and records |
| `kind: change` | Feature; add tooling and chore as equivalent primary kinds | `state_enums.py`, schemas, lifecycle routes, skill frontmatter and status records |
| `.specle/specs/` | Active changes collection `.specle/changes/` | `SpeclePaths`, locks, CLI, installed and blueprint guidance, tests and documentation |
| `spec.md` | Change overview `story.md` | `ArtifactName`, CLI, reconciliation, skills, blueprints and record migration |
| `specle specs` / `specs` skill | `specle list` / `list` skill | CLI, inventory, `ManagedSkill`, installed and packaged skill inventories |
| `specle spec --spec` | `specle change --story` | CLI argument parsing, artifact mapping, docs and tests |
| `current-change`, `current-sidecars` | Retain worktree-local selectors | Update gate, activation and existing sidecar workflow |
| `.specle/archive/` | Retain archive collection; migrate each overview last | Archive discovery, validation and migration guidance |
| `specle://` identifiers and product name | Retain unless a separately accepted decision requires change | Schema registry and external references |
| Spec in other meanings | Decide from role; no blanket mechanical substitution | Capability records, documentation, schema names and user-facing prose |

`ArtifactName` and `ChangeKind` already centralise several names, but `SpeclePaths.specs` and some reconciliation references still embed collection or artifact names. Update and validation currently share a validation path, so temporary migration guidance must survive while incomplete v1 changes remain. User-owned material is outside migration inspection and modification.

Internal change record and lock modules and their record, lock and report types use `change` terminology. The managed name-discovery workflow is `change-names`; the `syncspecs` skill becomes `sync`, while stable external schema identifiers retain their existing names. Existing session and pause-record identity fields retain their schema names to avoid conflating an item with a sidecar’s `change` parent relation.

The session registration CLI names its change argument `--change`. The session registry and pause/reservation record identity fields remain stable schema fields; no legacy CLI aliases are exposed.
