# Estimate: Retire sidecar skills

## T-shirt size: XL

The kind-specific definition contracts are bounded, but removing their separate entry points crosses managed skill and workflow guidance, lifecycle route declarations, Python inventory and next-action handling, generated indexes, update retirement and compatibility for existing sidecars.

## Breakdown

- New files: approximately 0–2, excluding planning artifacts.
- Modified files: approximately 20–35 across installed and packaged guidance, lifecycle and distribution code, documentation and tests.
- Tasks: approximately 8–12 implementation and verification slices.
- Risks: losing sidecar safeguards or named activation behavior; confusing durable kinds with skill names; treating project-owned skills as managed; breaking lifecycle graph validation or updates of existing installations.

## Confidence: Medium

The existing `bugfix` and `refactor` instructions supply the intended contracts. The exact scope of lifecycle declarations, managed enum use, generated resources and update cleanup needs inspection during design and implementation.

## Recommendation

Keep this as one change: the entry-point retirement and its replacement paths must remain coherent. Design the kind-specific definition and generic lifecycle hand-offs before task planning. Existing active and archived records remain readable without archive rewrites. Preserve unrelated control-record edits.

## Similar past work

`allow-sidecar-activation` established named sidecar activation and kind-specific safeguards. `rename-changes-to-specs` moved creation to `define`. `refactor-common-workflows` introduced shared procedures and managed-resource distribution.
