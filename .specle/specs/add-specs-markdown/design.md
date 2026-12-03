# Design: Markdown spec inventory

## Overview

Add a mutually exclusive `--markdown` flag to `specle specs` and render the existing inventory snapshot as Markdown. The inventory and lifecycle logic remain the single source of rows and conditional fields.

## Architecture

`main.build_parser` selects the format, `_report_specs` gathers its existing rows, then a presentation helper renders a Markdown table. Extract genuinely reusable Markdown formatting primitives where they fit both this table and `status_report`; preserve status Markdown output exactly. If the existing status renderer has no suitable shared primitive, use a small general table renderer without artificially coupling unrelated structures.

## Output and errors

Use the existing human-readable columns and values in their existing order, including conditional `local_active` and `diagnostic` columns. Render headers and separator even when there are no rows so the output remains a valid table. Escape Markdown table delimiters and backslashes, and represent embedded line breaks without breaking rows. Preserve existing standard-error diagnostics, filtering, ordering and lifecycle decisions. Parser rejection of conflicting format flags follows argparse's existing mutual-exclusion handling.

## Capability impact

Update the existing inventory capability: users can request Markdown for active or archived inventory. Existing reporting and synchronization behaviour remain unchanged.

## Verification

Exercise active, archived and empty inventories; conditional columns, diagnostics and table-sensitive data; conflicting flags; and regression behaviour for TSV, CSV, JSON and Markdown status. Run the repository's Python, lint, formatting, type and applicable document checks.
