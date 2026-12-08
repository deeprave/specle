# Design: Transition-driven milestones and useful handoff

## Overview

Keep lifecycle transitions agent-owned. The portable context policy defines when and how to maintain the handoff; lifecycle owners remind the agent immediately before a relevant durable transition and reconcile the handoff after the event is evidenced. No CLI transition service or new command is introduced.

## Architecture

A transition owner reads the applicable context policy and project choices before a first activation, new approved-to-committed delivery, or archival. Immediately before changing durable state it identifies the potential event and its existing evidence, then performs the lifecycle operation. Only after the transition or archive event is established does it record or reconcile the milestone. A reminder before the update is not permission to announce an event that might fail.

Add concise reminders at each actual transition path in the portable skill blueprints, including normal and spike activation, sidecar activation and direct abbreviated execution, delivery, completion for every delivery model, and cancellation. Cover joint deliveries per affected spec, and avoid treating a retry, revision, unrelated commit or paused spike delivery as a new event. Reference shared policy rather than reproducing all rules. Preserve existing local changes when updating installed managed copies.

## Event identity and recovery

Use the spec name and a stable event kind and durable event identity as optional milestone metadata, permissible under the existing schema. First activation uses its recorded `activated_at`; new delivery uses the durable delivery identity established by its model; archival uses the recorded terminal outcome and archive timestamp. The status schema permits `activated_at`, `archived_at`, `cancelled_at`, and delivery metadata. Normal and spike activation already establish `activated_at`; sidecar execution currently does not, so the first sidecar commencement must set it once before registering the sidecar, retaining it on resume. Local delivery records commit and branch; PR delivery records the request reference and branches. Use the PR reference for a PR delivery and the initial implementation commit for a non-PR delivery, retaining that original identity when the same delivery is updated. When evidence does not uniquely establish an event, report the ambiguity instead of inventing identity or assuming a new delivery.

Before adding a milestone, match this identity against retained entries. On a retry, reconcile an evidenced event if its entry is absent; do not append a second matching entry. Legacy entries may lack structured identity: compare their spec, outcome and available evidence and avoid assuming equivalence when ambiguous. Pruning the history to roughly 8–12 entries makes deduplication possible only for retained entries; do not recreate historical milestones after pruning or infer a missing event from a skill invocation alone. Make retry instructions explicit for the relevant transition owners, including archive retries that must not alter immutable archive records.

For a committed item archived as complete, describe archival finalisation and the evidenced final-delivery state. An open PR is awaiting merge, not delivered. Cancellation and other eligible archive outcomes get one accurate milestone each. Never block the lifecycle transition on missing, disabled, malformed, or unwritable optional context; report the maintenance failure and preserve the original file for recovery.

## Handoff data and guidance

Keep the current permissive `context/1.0` shape. Describe optional event metadata and practical current handoff context without requiring schema changes or fixed empty fields. Direct agents to refresh or remove stale focus, material reasoning, unresolved decisions, blockers and next steps when helpful; retain todos, directives, unrelated entries and project preferences. Retain the reviewer write-permission rule and ignored, worktree-local, non-authoritative boundary. Do not impose concurrent-update coordination or copy context between worktrees.

## Capability impact

Update **Worktree hand-off context**: specify useful current handoff and transition-driven, evidence-backed, retry-aware milestones while retaining its existing separation from authoritative lifecycle state. The capability proposal is recorded separately; current capability records change only at completion.

## Verification

Review each relevant transition path against the policy, including sidecar and spike activation, joint deliveries, direct and branch delivery, cancellation, failed context writes, retries and archival before PR merge. Use meaningful behavioural or workflow evaluation where practical without adding tests that merely assert prose. Run the project's existing quality gates and Specle validation. The policy-based approach relies on agents following instructions; it is not an automatic event observer.
