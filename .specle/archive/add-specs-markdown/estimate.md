# Estimate: Markdown spec inventory

## T-shirt size

M

## Breakdown

Approximately one shared formatting module if justified, three to five modified source and documentation files, and focused CLI tests. Five tasks cover formatting, output wiring, regression coverage, documentation and verification. The main risk is changing existing output while extracting shared formatting or mishandling Markdown table cells.

## Confidence

Medium: inventory and status currently use different presentation shapes, so the extent of safe sharing needs implementation-level assessment.

## Recommendation

Design the output and shared formatting boundary before implementation. Preserve existing output and avoid imposing a table abstraction on status headings or bullets.

## Similar past work

`add-specle-status` added Markdown status output; `add-specle-changes-index` established the inventory formats.
