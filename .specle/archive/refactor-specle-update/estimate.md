# Estimate: Refactor Specle update

## T-shirt size

L

## Breakdown

Modify approximately 15–30 source, blueprint, documentation and test files, including all managed skill and policy frontmatter; anticipate 6–9 tasks. Inventory parsing, version comparison, update planning, validation, release guidance and the generated index interact. Remove only manifest and fingerprint support specific to managed update and validation.

## Confidence

Medium. The release-version rule and policy behavior are established; representation for potential supporting files without frontmatter is deferred until needed.

## Recommendation

Design the version and update contract before implementation, retaining unmanaged collision handling and all-or-nothing preflight. No API, schema or project version bump is authorised by this estimate.

## Similar past work

The archived `change-manifest-scope` change removed manifest generation and established the interim update behavior. `consolidate-state-enums` and `refactor-change-record` changed shared inventory or lifecycle interfaces across consumers.
