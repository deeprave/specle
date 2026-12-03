# Requirements: Markdown output for spec inventory

## Problem

`specle specs` reports inventory in tab-separated, CSV or JSON formats, while `specle status --markdown` can produce Markdown source. Users cannot request a directly readable Markdown inventory using the CLI.

## Requested outcome

Add `--markdown` to `specle specs` to render its inventory as Markdown source. Reuse or generalise existing Markdown formatting where it provides a clear shared interface, including the formatting used by `specle status`, without forcing unrelated output into an unsuitable abstraction.

## Requirements

- Render the same inventory information, ordering, optional columns, diagnostics and lifecycle-derived values as the existing specs output in a readable Markdown table. Support active and archived inventories.
- Make `--markdown` mutually exclusive with the existing JSON and CSV output modes. Preserve existing output and selection behaviour when the flag is absent.
- Represent cell content safely in a Markdown table, including characters that would otherwise break its structure. Handle empty inventories and optional values clearly.
- Inspect existing Markdown formatting and share a generic formatter where the formats genuinely overlap; retain the observable output of `specle status --markdown`.
- Keep the command read-only and retain its existing error and diagnostic behaviour. Update CLI help and relevant user-facing documentation.

## Acceptance criteria

1. `specle specs --markdown` and `specle specs --archive --markdown` produce valid, readable Markdown reflecting their respective inventory records.
2. Markdown output preserves the fields and conditional information provided by the existing human-readable inventory, including diagnostics and local activity when applicable.
3. Mutually exclusive output options are rejected and existing TSV, CSV, JSON and status Markdown behaviours remain unchanged.
4. Behaviour-focused tests cover representative active and archived records, empty output, optional columns and table-sensitive content, along with any shared formatter.

## Boundaries

No new spec lifecycle behaviour, schema version or unrelated CLI output change is required. The existing context todo about Markdown output describes this same work and is not an independent dependency.
