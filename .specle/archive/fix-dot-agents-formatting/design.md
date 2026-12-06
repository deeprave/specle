# Design: Fix agent document formatting

## Overview

Normalise the packaged blueprint documents with the selected Prettier baseline, then keep the checked-in managed `.agents/` copy byte-equivalent to the corresponding source resources. Treat the generated skill index as a rendered artifact with one shared JSON serialisation contract across installation, update and explicit regeneration.

The formatter baseline is Prettier's supported Markdown, YAML and JSON formatting with `proseWrap: "preserve"`, run without adopting a host project's configuration. `preserve` is Prettier's documented default and leaves existing Markdown paragraph wrapping intact, so it is compatible with the project rule against hard-wrapping prose. The formatter command used for verification must explicitly select this baseline rather than discovering and applying a host project's root configuration.

## Architecture

```text
blueprint Markdown and policy resources
        │ formatted source of truth
        ▼
inventory init/update copy operations ──► managed .agents/ documents
        │                                      │
        └── shared skill-index renderer ───────┘
                         ▼
                  index.json (stable JSON)
```

1. Reformat only package-owned blueprint resources and their repository-managed installed counterparts, preserving semantic content and metadata.
2. Define a narrow formatter invocation/configuration for those resources that disables configuration discovery from a target host project and preserves Markdown wrapping.
3. During bootstrap, retain the formatted onboarding block for a new `.agents/AGENTS.md`; during update, normalise only the complete legacy canonical `md`-fenced onboarding block, including its matching opening and closing markers. Preserve all other existing shared guidance.
4. Consolidate or parameterise generated index rendering so init, update and `specle index` produce the same Prettier-compatible JSON layout and final newline.
5. Verify formatting in the source set and fresh initialised and updated fixtures, rather than reformatting arbitrary target files.

## API / data

No command-line or schema API changes are planned. The skill-index JSON shape, ordering, data values, UTF-8 encoding and file mode remain unchanged; only its whitespace representation may change where required for the selected formatter baseline.

Affected capability: **MODIFIED — Managed skill distribution**. Initialisation, update and index regeneration continue to preserve project-owned material while producing consistently formatted managed artifacts.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Formatter is unavailable during an optional local formatting check | Report the unavailable prerequisite; do not alter source or target files. |
| A formatter check finds a managed artifact differs | Fail the focused check with its path so the source or renderer can be corrected. |
| Managed inventory or index generation fails | Preserve existing atomic-install/update and index-replacement error handling. |
| A proposed formatter setting would hard-wrap prose or affect host-owned files | Stop before implementation and seek user direction; do not silently relax the repository rule or broaden scope. |

## Report/output rendering

The generated skill index remains pretty-printed JSON with a trailing newline and the existing object content. Installation, update and explicit index regeneration produce the same representation for equivalent inventories.

## Verification strategy

- Use manual formatter checks for the reported Markdown and YAML cases: fenced onboarding marker content, frontmatter quote representation, nested numbered-list continuation indentation, and preserved unwrapped prose. Do not add formatting-specific automated tests.
- Exercise a fresh `specle init` target and update/index regeneration, checking only managed paths and source-to-installed parity.
- Run the explicit formatter check against the blueprint and fresh installed fixture using the selected no-host-config, preserved-prose settings.
- Run the established document checks plus `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, and `uv run ty check`.
