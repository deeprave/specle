# Estimate: Display Specle artifacts

## T-shirt size

M

## Breakdown

Approximately one new command implementation or module, changes to the CLI, record artifact names and documentation, plus focused tests. Four to six tasks cover selection, file display, status YAML, errors and verification. Key risks are faithful YAML rendering and resolving active versus archived records without changing them.

## Confidence

Medium: existing SpecRecord and SpeclePaths provide a foundation, but YAML serialization needs to accommodate the complete status shape, including nulls and empty collections.

## Recommendation

Design and test name resolution and serialization before implementation. Use the existing active-and-archive resolution mechanism, which already rejects duplicates.

## Similar past work

`refactor-change-record` introduced SpecRecord; `add-specle-status` and `add-specs-markdown` added read-only CLI reporting.
