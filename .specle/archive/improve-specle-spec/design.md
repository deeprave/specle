# Design: Improve the spec and capability commands

## Overview

Separate worktree-context display, spec-artifact display, and capability browsing without altering lifecycle state. `specle spec` with no arguments becomes a compact, read-only current-context view. Its existing artifact flags remain the explicit route for reading a selected or named spec artifact. A new `specle capability [name]` command owns capability listing and named-record display.

```text
specle spec
  └─ render current selection tree (or -)

specle spec [SPEC] [--list|--artifact]
  └─ shared optional-spec resolver
       └─ default spec.md, list readable artifacts, or render requested artifact

specle spec --<artifact> [SPEC]
  └─ shared optional-spec resolver
       └─ locate selected or explicit spec → render artifact

specle capability [NAME]
  ├─ no NAME → enumerate capability records in deterministic order
  └─ NAME    → validate name → read exactly one capability record
```

## Architecture

1. Refactor parser construction so bare `spec` renders current context; a named `spec` defaults to `spec.md`; artifact flags and `--list` use the shared resolver. `--list` is mutually exclusive with artifact flags and emits only readable, present standard artifacts in this order: `spec.md`, `requirements.md`, `estimate.md`, `design.md`, `capabilities.md`, `tasks.md`, `status.json`.
2. Add a `capability` subcommand with one optional capability-name positional argument. Its no-name path lists readable capability record names in deterministic filename order; its named path validates the stable name and reads `<name>.md`. It retains the existing regular-file and decoding error handling.
3. Introduce a shared asynchronous optional-spec resolver near the existing `SpecRecord` lookup boundary. Given a target root and an optional explicit name, it obtains the current selected name only when omitted, preserves explicit-name validation and duplicate detection through `SpecRecord.locate`, and raises an actionable no-selection diagnostic when selection is required but absent. Apply it to every existing CLI path that accepts an optional identifier whose semantic type is a spec; do not apply it to capability, directory, path, session, reconciliation-operation, or other argument types.
4. Add a read-only current-context renderer. It reads the current selector and uses an ordered sidecar-registry interpretation that preserves valid registry order while retaining existing diagnostics for unreadable, invalid, duplicate, missing, terminal, or non-sidecar entries. It renders `-` when no normal spec is selected, then renders valid sidecars beneath the selected name with `├` and `└` branches. Registry diagnostics appear separately and no registry or selection data is changed.
5. Reuse existing record snapshot and lifecycle validation rather than inferring sidecar status from directory names. The current sorted `read_active_sidecars` API remains suitable for existing callers; the new ordered rendering path does not alter its ordering contract.
6. Update CLI help, capability and inventory documentation/contracts, and focused tests. Add repository-level reviewer guidance under `.specle/specs/` describing active records, proposed capability deltas, the current ledger, and Complete's application role. Add a conditional PR Notes reminder to project delivery guidance. Keep installed and blueprint material aligned only where the public command help is represented there.
7. Update the installed and blueprint Design skills with an explicit test-strategy prohibition on assertions that removed or renamed interfaces do not exist. Require supported observable behaviour and specified error contracts instead, and a final scan that removes negative-existence assertions.

## API / data

- No status, lifecycle, selection, or capability-record schema changes are required.
- The shared resolver accepts `name: str | None` and returns a located `SpecRecord`; it is responsible only for optional spec identity, not generic CLI arguments.
- The current-context renderer returns printed text only. Its tree shape is:

```text
<selected spec or ->
  ├ <sidecar>
  └ <last sidecar>
```

- `specle capability` emits one capability name per line for its listing and emits the stored Markdown document for a named capability. The spec proposal flag is `--capabilities`, matching `capabilities.md`.
- `specle spec [SPEC] --list` emits `<spec> has:` followed by two-space-indented readable standard artifact filenames in the documented standard-artifact order.
- `.specle/specs/README.md` is repository guidance, not an active spec or capability record; it explains how to interpret active spec artifacts during review.
- The Design skill's planning rule applies to every test strategy, including command-line options and internal symbols; its installed and blueprint copies are identical managed resources.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Artifact option omits a name and no spec is selected | Shared resolver stops with an actionable no-selection diagnostic. |
| Explicit spec name is invalid, missing, or duplicated | Preserve existing validation, lookup, and duplicate diagnostics. |
| Missing artifact | Report `<spec> has no artifact: <filename>`. |
| List request with no selection | Shared resolver reports the same actionable no-selection diagnostic as other artifact views. |
| Sidecar registry is unreadable or has invalid/stale entries | Render valid context available and report existing-style diagnostics; do not repair the registry. |
| No capability records exist | Print an empty deterministic listing without error. |
| Named capability is invalid, missing, unreadable, or malformed | Stop with an actionable diagnostic and no mutation. |

## Report/output rendering

```text
add-completeless-support
  ├ fix-doc-link
  └ refactor-parser
```

Without a selection:

```text
-
```

Capability listing:

```text
delivery
inventory
workflow
```

## Capability impact

- **MODIFIED `inventory`** — current-spec context and artifact display become separate explicit paths; capability display moves to its own command.
- **MODIFIED `sidecars`** — the CLI renders registry order without changing registration or lifecycle behaviour.
- **MODIFIED `workflow-help`** — public CLI help describes the dedicated capability command.

## Test strategy

- Cover bare `specle spec` with no selection, one or more valid sidecars, registry-order preservation, and every sidecar registry diagnostic class without mutation.
- Cover every retained spec artifact option with explicit and selected names, no-selection errors, archived records, invalid names, and duplicate identities.
- Cover `specle capability` deterministic empty and populated listings, named display, invalid names, missing files, unreadable files, and help output.
- Cover bare and explicitly named `specle spec` context rendering, including explicit-name validation and lookup diagnostics; assert it never performs capability lookup.
- Cover supported `--capabilities` behaviour without asserting that the obsolete singular spelling is rejected.
- Cover `--list` with explicit and selected specs, no selection, mutual exclusion, missing and unreadable artifacts, and the documented standard-artifact order.
- Review `.specle/specs/README.md` and `.agents/project/delivery.md` for the proposed-capability lifecycle explanation and conditional PR Notes prompt.
- Verify the installed and blueprint Design skills contain identical prohibition and final test-strategy scan language.
- Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, and `uv run specle validate . --verbose`.
