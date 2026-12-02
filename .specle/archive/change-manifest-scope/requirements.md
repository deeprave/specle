# Requirements: Remove manifest command and maintained file

## Problem

`specle manifest` and the maintained blueprint manifest are release-maintenance machinery that is being retired as Specle moves away from manifest-based update tracking.

## Intended outcome

Remove the manifest CLI operation, the maintained blueprint manifest and its dedicated documentation, and reconcile the local release skill. Continue to support installation and update until their underlying manifest and fingerprint logic is replaced separately.

## Scope and boundaries

- Remove parser registration and CLI dispatch for `manifest`, including its help and CLI-specific imports.
- Remove `src/specle/blueprints/manifest` and `docs/MANIFEST.md`.
- Update the local-only `release` skill: remove manifest generation, its output check and the manifest-specific restriction on release version syntax; retain PEP 440 validation, version ordering, release checks and other authorised release steps.
- Retain the manifest-reading and fingerprinting code currently used by update until the separately defined `refactor-specle-update` change. The existing absent-manifest path produces an empty generation inventory, so update must continue without failing. Managed skill upgrades and removals do not require confirmation; unmanaged skill collisions do.
- Do not alter unrelated manifest concepts, spec formats, release versions or schemas. Do not retain or create tests whose purpose is to assert that removed or renamed items no longer exist.

## Acceptance criteria

1. THE CLI SHALL no longer provide the release-manifest generation operation.
2. THE release workflow SHALL not invoke that operation or apply manifest-specific version restrictions; its PEP 440 and existing release safeguards SHALL remain intact.
3. THE maintained blueprint manifest and its dedicated documentation SHALL be removed.
4. Installation and update SHALL continue to operate without the maintained manifest using the no-generation handling; other CLI commands SHALL retain their existing behaviour.

## Verification direction

Run meaningful CLI, installation, update and release-workflow checks and the required project quality gates. Verify update behaviour when provenance is unavailable; remove obsolete command tests rather than testing for the absence of removed items.

5. Managed skill upgrades and removals SHALL proceed without confirmation; overwriting an unmanaged skill SHALL require confirmation.

6. WHEN an update has an unresolved confirmation-required conflict, THE updater SHALL apply none of its planned actions until the conflict is resolved or explicitly overridden.
7. THE update guidance SHALL explain that differing managed policies require confirmation when prior provenance is unavailable.
