# Estimate: Refactor common workflows

## T-shirt size: XL

## Breakdown

- New files: approximately 8–18, depending on the workflow set, managed policy changes and verification support selected in design.
- Modified files: approximately 35–70 across installed and packaged skills and policies, CLI distribution and validation, documentation and tests.
- Estimated top-level tasks: approximately 8–12; the eventual plan will depend on the selected workflow boundaries.
- Key risks: changing lifecycle, reservation, locking or confirmation behavior while extracting instructions; mismatches between installed and packaged guidance; safely handling project-owned files and broken references; and preserving init/update conflict and dry-run behavior.

## Confidence: Medium

The audit covers 29 distributed and two project-only skills and identifies concrete repeated procedures and policy material. Exact workflow boundaries, reference syntax, inventory representation and the scope of validation remain design decisions, so file and task counts are ranges.

## Recommendation

Proceed to design before planning. Keep the full audit-to-distribution change coherent: shared workflows are only useful when agents can resolve them and projects can install and validate them. Preserve each caller's specific stop conditions and avoid converting every repeated sentence into a workflow. Consider incremental implementation within the change rather than assuming a dependency on another pending spec.

## Similar past work

`support-control-plane` changed shared path resolution and many installed and packaged skills; `add-spec-locking` introduced coordinated operation guidance and CLI support; `fix-specle-update` separately addresses installed-tool self-update and is not a prerequisite.
