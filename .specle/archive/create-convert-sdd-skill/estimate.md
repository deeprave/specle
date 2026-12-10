# Estimate: Create an SDD conversion skill

## T-shirt size

L

## Breakdown

Add one managed `convert-sdd` skill, offline mapping material for seven supported SDD systems, and behaviour-focused tests for discovery, mapping, source-reported progress, project-safety decisions, and unknown-SDD handling. Modify approximately 6–10 inventory, blueprint, installed-skill, documentation, and test files. Plan approximately 7–10 tasks covering the portable conversion workflow, bundled mapping structure, managed-inventory integration, and representative conversion scenarios.

## Key risks

- The mappings must be evidence-backed and useful offline without turning source-system conventions into unsupported Specle behaviour.
- A one-argument skill contract must still surface required questions when an unknown system, custom layout, source hierarchy, or source-control state makes conversion ambiguous.
- Conversion must avoid competing sources of truth, destructive source handling, and overstating source-reported task progress as verification.
- Every bundled artifact must remain packageable, installable, and consistent with the active managed-skill inventory.

## Confidence

Medium. The current skill packaging and inventory conventions are established, but the seven external-system mappings and their safe generic fallback need focused research and design.

## Recommendation

Run `design` before task planning. Define the command and mapping layout, the discovery and user-decision sequence, the treatment of unknown systems and hierarchy, and how installed and blueprint copies remain aligned.

## Similar past work

The archived `add-skill-blueprints` and `add-session-skill` changes established managed-skill packaging and host-aware guidance. `support-reference-documents` established the optional supporting-material boundary used by conversion.
