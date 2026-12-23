# Add Markdown output to specle specs

## Problem

The spec inventory can be displayed as TSV, CSV or JSON, but it cannot be emitted as Markdown source for sharing or inclusion in documents.

## Intended outcome

Add `specle specs --markdown` to render the same inventory as a readable Markdown table, including active or archived records, their existing conditional columns and diagnostics. Preserve the existing ordering, lifecycle information, selection and error behaviour. Make Markdown mutually exclusive with the existing JSON and CSV formats; the default output remains unchanged.

Examine the existing `specle status --markdown` renderer and share a generic formatting interface where it fits both outputs. Preserve status output and avoid an abstraction that forces unrelated formats together. Safely represent table-sensitive cell contents and handle empty inventories. Update the command help and applicable documentation.

## Verification

Exercise Markdown output for active and archived specs, optional fields and diagnostics, empty inventories and table-sensitive data. Verify mutually exclusive format options and existing TSV, CSV, JSON and status Markdown behaviour.
