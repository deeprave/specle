# Make Specle status concise by default

## Current behaviour and problem

`specle status` prints the current selected spec, locally active sidecars and worktree branch/status, then automatically renders all supported lists in optional `.specle/context.json`. The installed `status` skill likewise instructs agents to display milestones, todos and other context lists. As hand-off context grows, routine status becomes unnecessarily verbose.

## Expected behaviour

By default, report only current spec and sidecar status and branch/worktree information. Discover top-level context keys dynamically and allow each section to be included directly by its key as `--<key>`, individually or together; for example `--milestones`, `--todos` and `--ideas`. Add `--all` to include all available context sections, including custom sections. Preserve existing `--markdown` rendering, missing-context tolerance, read-only behaviour and lifecycle/sidecar reporting. Keep the status skill and CLI guidance aligned.

Users and agents may add other sections to the permissive context document. Interpret and display available section values according to their contents without hard-coded argument names for context keys. Account for reserved options, unrecognised flags and help text rather than mistaking typos for context keys.

For entries with standard fields, show concise identifying information by default and omit `detail` and additional fields. `--verbose` includes those fields in full, preserving structured values and working with individually requested sections and `--all`. Custom sections with other shapes remain readable.

The status skill must make the matching agent-facing modes explicit: `status` provides abbreviated status, `status <section>` adds the requested context section, and `status <all>` adds every available context section. Keep the installed skill and its blueprint aligned without changing their managed version metadata.

Interpret entries in mixed lists individually so a nonstandard item does not cause standard entries' detail to appear without `--verbose`. Where output lines are shortened, end them with an ellipsis to make truncation visible.

The top-level `specle --version` and `specle -v` options must report the installed Specle version. These options are currently missing.

## Reproduction and likely cause

Run `specle status` in a workspace with non-empty milestones, todos and ideas: the default prints each section without being asked. `report_status` currently calls `_context` unconditionally, and `_context` iterates over all list-valued context sections; the status skill asks agents to do the same. The CLI is built with `argparse` and currently exposes `--markdown`.

The fix makes context rendering opt-in, validates requested section names against the context's current keys, and renders their values according to their contents. The CLI obtains its version from the installed distribution metadata. Regression coverage in `tests/test_status_options.py` exercises these behaviours.

## Verification direction

Verify concise defaults and independent and combined section choices, `--all` including custom sections, custom-section behaviour once agreed, text and Markdown modes, missing or malformed context, unknown options, and unchanged read-only spec, sidecar and worktree reporting. Verify both version options report the installed version.
