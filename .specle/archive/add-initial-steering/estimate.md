# Estimate: Add initial steering

## T-shirt size

M

## Breakdown

Approximately one shared bootstrap/link module, changes to distribution initialisation and update, blueprint and onboarding documentation, and behavioural tests. Expect five implementation and verification tasks. The main risks are preserving user-authored documents, correctly handling partial guidance and symlink boundaries, and applying link setup even when update has no managed document changes.

## Confidence

Medium: existing staged distribution updates and no-op update paths require careful integration.

## Recommendation

Use a shared async bootstrap and Claude-link interface, exercise actual init and update outcomes, and preserve existing conflict and dry-run behaviour.

## Similar past work

The archived `refactor-specle-update` change established managed distribution update and preflight behaviour.
