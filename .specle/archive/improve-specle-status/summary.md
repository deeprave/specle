# Summary: Make Specle status concise

## Summary

Specle status now keeps routine worktree output concise while allowing people and agents to request the context they need.

## Outcome

`specle status` reports current work without automatically printing hand-off context. Users can request individual dynamically discovered sections or all sections, choose verbose entry detail when needed, and obtain the installed version from the CLI.

## What changed

- Added opt-in context rendering with dynamic section selection, all-sections output, concise mixed-entry rendering, and visible truncation.
- Documented the matching abbreviated, named-section, and all-sections modes in the installed and bundled status skills.
- Strengthened rejection coverage for unknown status options.

## Key decisions and limits

Context remains optional and local. The status skill’s section and all arguments describe its agent-facing interface rather than CLI argument syntax.
