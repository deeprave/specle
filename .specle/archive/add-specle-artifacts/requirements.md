# Requirements: Display Specle artifacts

## Problem

Users cannot display an individual spec artifact or current capability record through a dedicated Specle CLI command.

## Requested interface

- `specle spec --spec <change>` displays the spec's `spec.md`.
- `specle spec --requirements <change>` displays `requirements.md`.
- `specle spec --capability <change>` displays the spec's `capabilities.md` proposal.
- `specle spec --design <change>` displays `design.md`.
- `specle spec --tasks <change>` displays `tasks.md`.
- `specle spec --status <change>` displays the spec status as YAML.
- `specle spec <name>` displays `.specle/capability/<name>.md`.

## Behaviour

For an artifact option, an omitted change name defaults to the selected spec; report an error if no spec is selected. The bare `specle spec <name>` form always names a current capability. Display the selected document's content without modifying it. Use existing spec record and path facilities where appropriate. A missing or unreadable named record or artifact should produce a clear error rather than silently displaying unrelated content. Existing artifacts in active and archived spec directories remain reachable even when their status is missing or invalid; report missing or unreadable status when requested. The status view displays the record as readable YAML using the existing JSON schema and StrictYAML where suitable, without adding PyYAML. Specle does not need to read the displayed YAML back. Name handling follows existing Specle naming rules.

## Preparation decision

Provide a generic direct spec-location function that checks the exact requested name under both active and archive directories and reports a duplicate when it exists in both. Use it for explicit and selected spec names without snapshotting or scanning the inventory. Do not scan for case-fold-equivalent names.

## Verification

Exercise each artifact and capability selection, YAML status display, missing and unreadable files, duplicate active and archived names and preservation of the worktree. Preserve existing CLI behaviour and avoid an API or schema version bump.
