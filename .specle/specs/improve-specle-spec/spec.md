# Improve the spec and capability commands

The current `specle spec` command overloads a bare argument as a capability name and requires an artifact option to display spec material. It does not provide a concise view of the selected spec and its registered sidecars. This obscures the worktree's active local context and makes capability discovery depend on an unrelated command.

Make bare `specle spec` display the selected spec followed by its registered sidecars, if any, as a compact tree. Use the existing `.specle/current-change` selector as the authoritative current-spec source; display `-` when no spec is selected. Keep registered sidecars in their local registry order and make absent sidecars visibly absent rather than silently inventing entries.

Every CLI operation that accepts an optional spec identifier should use one shared resolver: an omitted identifier selects the current spec, while an explicit identifier keeps its existing validation and lookup behaviour. Commands that do not operate on specs, and commands whose argument has another meaning, remain unchanged.

Move capability browsing to `specle capability`. With no argument it lists every capability; with a capability name it displays that capability's record. `specle spec <name>` displays that spec's `spec.md`; `--list` displays readable standard artifact filenames; and a missing named artifact identifies both spec and filename. Existing artifact flags remain spec-oriented and use the shared current-spec resolver when their spec argument is omitted. Add reviewer guidance explaining that each active spec's `capabilities.md` is a proposal applied to the current ledger only by `complete`. Make the managed Design skill prohibit planning tests for removed interfaces and direct test strategies to supported observable behaviour only.

## Verification direction

Exercise bare spec display with and without a selected spec, with valid and stale sidecars, and with explicit spec artifact selection. Exercise every affected optional-spec command for omitted and explicit identifiers, including no-selection diagnostics. Exercise capability listing and named capability display, invalid or missing names, command help, and supported existing spec artifact options. Review the capability-proposal and delivery guidance for clear lifecycle ownership. Verify that the installed and blueprint Design skills contain the same prohibition on non-existence tests.
