# Estimate: Support reference documents in specs

## T-shirt size

M

## Breakdown

Modify approximately 14–20 workflow, blueprint, documentation, and test files. Plan approximately five tasks: establish the portable reference-material policy and per-spec convention; teach relevant lifecycle skills to discover material safely; preserve it through archiving and related operations; update user-facing guidance; and verify the behaviour. The main risk is incomplete lifecycle coverage or treating untrusted reference content as instructions.

## Confidence

Medium: the user-facing boundary is clear, but the exact set of workflows and preservation paths must be established during design.

## Recommendation

Design the portable policy and map its discovery contract to the workflows that read, move, or archive spec directories before implementation. The work is cohesive and does not warrant splitting: directory preservation and safe discovery are one feature.

## Similar past work

The archived `add-specle-artifacts` and `add-specs-markdown` changes established and evolved per-spec artifacts and their lifecycle handling.
