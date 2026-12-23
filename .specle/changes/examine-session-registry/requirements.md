# Requirements: Examine session registry contention

## Requirement 1: Assess independent session resources

1. The change SHALL identify which session operations and resources can be updated independently and which invariants require shared coordination.
2. The design SHALL evaluate the control directory’s per-spec session records and appropriately scoped locks alongside other approaches, without assuming they are the only acceptable solution.
3. The selected approach SHALL avoid unnecessary contention between operations on independent resources while coordinating operations that share state.

## Requirement 2: Preserve session behavior and data

1. Session registration, listing, update and cleanup SHALL retain their documented behavior unless an explicitly accepted design changes it.
2. Concurrent same-resource or multi-resource updates SHALL preserve consistency and SHALL NOT silently lose session associations or user work.
3. The design SHALL address stale records, interrupted operations, portable filesystem behavior and preservation of existing session data.

## Future multi-project context

Consider the possible project-scoped layout recorded in the spec, including shared and project-specific specs and archives, project-specific capabilities and sessions. Assess implications for session identity, scoping and coordination without assuming that multi-project support or the suggested layout is part of this change.

## Requirement 3: Verify the coordination boundary

1. Verification SHALL exercise independent session operations and confirm they do not require unnecessary common-resource contention.
2. Verification SHALL cover coordination where session operations share a resource, together with existing session command behavior.
3. The change SHALL identify its relationship to the shared session registry in the control plane without introducing an implicit dependency on that work.
