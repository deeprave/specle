# Estimate: Explore Lean lifecycle proof viability

## T-shirt size

**M** — the investigation has a deliberately small proof target, but it crosses formal modelling, lifecycle policy interpretation, local Lean tooling, and practical conformance design.

## Breakdown

- Research scope: establish a reproducible Lean 4/Lake setup; model a bounded lifecycle state and event relation; prove representative first-Build and corrective-Build invariants; compare the model with policy, skills, and lifecycle helpers; record adoption trade-offs.
- Effort: a focused prototype and evidence review, not a complete formalisation or runtime integration.
- Key risks:
  - Lifecycle wording can be operationally precise while still leaving formal preconditions or failure semantics ambiguous.
  - A model that omits too much may prove properties that do not cover the lifecycle rules; one that includes every external operational concern may become impractical to maintain.
  - Without a feasible conformance mechanism, the proof model could drift from the authoritative policy and implementation.
  - Toolchain installation or editor integration may be unsuitable for the supported macOS development environment.

## Confidence

**Medium.** Lean 4 has supported macOS tooling and the lifecycle policy contains identifiable state-machine rules, but the value of a maintained proof model depends on results from the prototype and drift assessment.

## Recommendation

Activate this spike for a bounded proof-of-concept. Start with normal status transitions, `first_build_at`, and alignment gating; only extend to review correction, sidecars, pause/resume, or delivery if the core model establishes a credible and maintainable path. Decide separately whether to adopt any resulting model, CI check, or policy-generation workflow.

## Similar past work

- `add-pause-and-resume` introduced durable `first_build_at` evidence for first Build and distinguishes lifecycle status from marker-backed normal suspension.
- `fix-build-alignment` proposes using that evidence to distinguish first-entry alignment from corrective Build re-entry.
- `add-spec-locking` records the unresolved coordination boundary for lifecycle operations without presuming a lock implementation.
