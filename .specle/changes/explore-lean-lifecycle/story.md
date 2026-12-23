# Explore Lean lifecycle proof viability

## Objective

Assess whether a small, executable Lean model can usefully prove properties of the Specle lifecycle and provide a practical conformance reference for its Markdown policies, skills, and lifecycle helpers.

The current lifecycle policy defines statuses, skill-owned transitions, durable evidence such as `first_build_at`, selection and sidecar rules, and pause/resume semantics in prose. This spike will determine whether those rules can be represented as a tractable state machine, which high-value invariants Lean can prove, and how any model could remain connected to the implemented workflow rather than becoming an isolated demonstration.

## Scope

- Install or use an isolated Lean 4 project suitable for macOS development without adding Lean as a production Specle dependency.
- Model a deliberately bounded lifecycle core: normal status transitions and the relevant durable state for first Build evidence and alignment gating.
- Prove a small representative set of safety properties, including write-once `first_build_at` and the distinction between a first Build confirmation and a later corrective Build entry.
- Assess extensions for review correction, sidecars, pause/resume, delivery, and concurrency without presuming that all must be modelled in the prototype.
- Compare the Lean transition relation with lifecycle policy, skill guidance, and any lifecycle-helper implementation, identifying drift risks and viable conformance mechanisms.
- Record findings, prototype location or reproducible setup, constraints, recommended scope, and a clear adopt/defer/no-action outcome.

## Boundaries

- This spike does not change lifecycle policy, skill behaviour, Python implementation, schemas, or required CI tooling.
- It does not claim that proving a Lean model automatically proves Markdown guidance or runtime code correct.
- It does not require a full model of delivery integrations, Git state, user intent, external authority, or cross-worktree coordination unless evidence shows a small bounded abstraction is essential.
- Any future Lean adoption remains a separate, independently defined change.

## Assumptions and risks

- The lifecycle policy is state-machine-like, but some operational rules may be too contextual or underspecified for direct formalisation.
- A model is only valuable if it can stay synchronised with authoritative policy and implementation at an acceptable maintenance cost.
- macOS tooling availability and a reproducible project setup are prerequisites for a useful local exploration, not an adoption decision.

## Expected outcome

Produce `findings.json` and `outcome.md` with the modelled boundary, proved or unproved properties, setup and reproducibility evidence, identified policy ambiguities or implementation drift, maintenance-cost assessment, and a user-directed recommendation for a narrowly scoped follow-up change or no further action.
