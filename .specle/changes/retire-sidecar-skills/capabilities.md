# Proposed capability changes: Retire sidecar skills

## Modified: Sidecar work

Use `define [<type>] <slug>` with `change` as the default and support `change`, `bugfix`, `refactor`, and `spike` types. Preserve the current sidecar kinds, non-selected activity, registry, first-Build relationship history, delivery and pause behavior. Move the complete kind-specific definition contracts and initial plans to `define` and prepare existing sidecars through shared generic guidance.

- **WHEN** a bugfix or refactor is defined, **THEN** `define` records the appropriate detailed spec and initial task plan without selecting, activating, registering or linking it.
- **WHEN** a named sidecar is activated, **THEN** shared preparation preserves its kind-specific safeguards and hands off to distil and Build without invoking a separate kind-specific skill.

## Modified: Managed skill distribution

Retire the managed bugfix and refactor skill entry points from the supported inventory and generated index. Existing deployment updates retire managed copies while preserving unrelated project-owned guidance and established safeguards.

## Modified: Spec lifecycle and planning

New definitions are published with all required artifacts and initial lifecycle state together so interrupted preparation leaves the final slug available for a retry.

Preserve kind-specific Build, verification, review and delivery contracts while routing sidecars through the generic lifecycle owners. Existing sidecar records remain usable without archive rewrites; normal change and spike paths remain intact.

## Modified: Release preparation

At the next release, retain retired skills in the skills changelog with *retired* in their version cells. Preserve historical entries and release-time version mapping.

## Modified: Workflow help

Describe the unified definition and named activation path accurately in installed and packaged entrypoints, skills, reporting and lifecycle documentation.

Sources: `spec.md`, `requirements.md`, `design.md`, `tasks.md`; current `sidecars.md`, `distribution.md`, `workflow.md` and `workflow-help.md` capability records.

## Modified: Spec names and discovery

The shared naming workflow retains existing name validity rules. Spec discovery skips period-prefixed collection entries, including temporary definitions. Spike estimation follows new publication or existing refinement after releasing locks.
