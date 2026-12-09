# Proposed capability changes

## Updated: Spec inventory and status

Update the “Inspect the current worktree” scenario in the “Report work state” requirement: `specle status` reports the selected spec, registered sidecars and worktree state without changing them; context sections are omitted unless requested.

### Scenario: Select context sections

- **WHEN** a user requests a context section using its dynamically discovered top-level key as `--<key>`
- **THEN** status displays that section in the requested output format without requiring a predefined option for the key

### Scenario: Display all context sections

- **WHEN** a user runs `specle status --all`
- **THEN** status displays all available context sections, including custom sections

### Scenario: Display context entry details

- **WHEN** a user requests context sections with `--verbose`
- **THEN** status includes each entry's detail and additional fields, preserving structured content; otherwise it displays concise identifying information

Mixed lists retain per-entry rendering, and any truncated output ends in an ellipsis.

### Scenario: Display the installed version

- **WHEN** a user runs `specle --version` or `specle -v`
- **THEN** the CLI reports the installed Specle version

Source: `spec.md` and `tasks.md` in this change. Preserve other inventory and status requirements and scenarios.
