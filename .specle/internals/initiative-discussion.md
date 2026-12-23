# Initiative record discussion

This note captures ideas for a potential Specle initiative record. It is exploratory, not an approved specification or a commitment to a particular schema, lifecycle, command, or terminology. It complements [the BMAD discussion](bmad-discussion.md).

## Motivation

A feature or other outcome can be too large or interconnected for one focused change, yet its constituent changes still need a shared purpose, coherent boundaries, and a place to record decisions that cross them. Specle could provide an initiative record that holds the overall analysis and plan and groups related changes while allowing each change to retain its own lifecycle and delivery.

This would give larger work a durable home without turning every change into a large spec or introducing mandatory hierarchy for small work. Specle's existing workflow remains the normal way to define, implement, verify, review, and deliver each change.

## Inspiration from BMAD

BMAD's current planning model uses an epic for a cohesive capability delivered by several stories, and an initiative for a broader outcome spanning related capabilities. These containers carry scope, requirements, constraints, completion criteria, and links to relevant shared design, as well as a breakdown into child work. A standalone epic does not require an initiative. BMAD can keep later work as thin outlines and refine it closer to implementation; it also assesses an epic's combined outcome after its constituent tickets finish.

Sources: [How BMAD works](https://docs.bmad-method.org/start/how-bmad-works/), [Write and slice the initiative](https://docs.bmad-method.org/plan/write-and-slice-the-initiative/), [Plan an epic's stories](https://docs.bmad-method.org/plan/break-work-into-stories-and-track-it/), and [Finish an epic](https://docs.bmad-method.org/learn/finish-an-epic/).

Specle can adopt the useful principle without copying BMAD's complete hierarchy, terminology, artifacts, or agent roles. Whether `initiative` is the right name and whether more than one grouping level is useful remain open questions.

## What an initiative might contain

An initiative could provide an overview and feature breakdown that explains:

- The problem or opportunity, intended users, desired outcomes, scope, and non-goals.
- Evidence, assumptions, material open questions, and decisions made during discovery.
- Shared requirements, constraints, design or architecture decisions, and references to supporting material when needed.
- Related existing and proposed changes, their purpose and boundaries, and how together they contribute to the outcome.
- Explicit prerequisites or sequencing where justified, as distinct from membership or a suggested order.
- An overall plan, progress, risks, and completion or verification criteria for the combined feature.

The breakdown could start with lightweight proposals and evolve as the work becomes clearer. A listed idea would not automatically be an active or defined change. Detailed child specifications could be developed when appropriate, while preserving decisions and shared constraints needed to keep the whole coherent.

## Independent changes and grouping

Initiative membership is a planning relationship, not itself a technical dependency, a change lifecycle transition, a worktree selection, or authority to deliver related work together. A member change should retain its own identity, scope, state, activation, implementation, verification, review, delivery, and archival history. Membership should not imply that every member must be active or complete at the same time, nor that they must share a branch, commit, pull request, or release.

The initiative can show the status of its members and their contribution to the shared outcome, but should not silently advance, cancel, reopen, or otherwise alter their states. The parent should assess whether the overall outcome is met using appropriate combined evidence; completion of all listed changes alone may not establish that the intended capability works together. Equally, deciding that the initiative's goals have changed may require an explicit decision about unfinished or unnecessary members rather than automatically cancelling them.

Specle currently treats specs as independent by default. Its lifecycle policy permits dependencies for an explicit user decision or an obvious, already-implemented technical prerequisite. An initiative could group related work without inventing dependencies, while making any explicitly agreed dependencies and their implications visible. How shared decisions and explicit planned prerequisites interact with the current independence rules needs deliberate design. Initiative membership must also remain distinct from existing parent/sidecar relationships, which describe particular linked delivery behaviour.

## Overlaying an initiative on existing work

An initiative should not have to exist before its constituent changes. Often a single planned feature becomes too large for one spec and is split, or work on an existing spec reveals further related ideas. It should be possible to create an initiative at that point, adopt relevant existing specs, and perform a more complete analysis and plan for the overall feature.

Adoption could link already defined, active, completed, or archived work when appropriate, subject to the eventual record model and access rules. It should preserve each adopted spec's identity, current lifecycle and history, prior decisions, and delivery evidence. An initiative should not assume that a completed change is pending again or rewrite its historical outcome. Existing work may already have overlapping boundaries, open questions, dependencies, or partially delivered behaviour; analyse and reconcile these explicitly rather than silently reinterpreting or duplicating them.

Splitting an existing spec raises additional decisions: which scope stays in the original, what becomes new changes, how to preserve accepted requirements and work already performed, and whether any lifecycle revision or user decision is needed. Creating an initiative should not itself perform a split or modify child scope without the appropriate workflow and authority.

## Overall progress and completion

An initiative's state should represent the overall planning and outcome, not replace the recorded state of its members. Consider how to report proposed, defined, active, completed, cancelled, or archived members, and how to distinguish a member's implementation or delivery from satisfaction of the initiative's combined outcome.

Overall verification might include cross-change integration, shared requirements, operational behaviour, and evidence that the intended feature works as a whole. The necessary evidence should be proportional to the initiative. Define what happens when scope changes, a member is cancelled or delivered separately, an external dependency remains, or a feature is intentionally closed with some ideas deferred.

## Example: adaptable Specle installations

The proposed work to render Specle blueprints using Chevron, define installation profiles and an installation record, prefix portable skill names, and support agent-specific packages could be one initiative. Its shared record could describe the outcome and compatibility decisions, then link focused changes as they are defined or adopted. A suggested implementation order would be distinct from binding prerequisites, and each change could still be planned, verified, and delivered independently where its actual requirements allow.

## Questions for further design

- Is `initiative` the best term, and is a single optional grouping level sufficient?
- What distinguishes an initiative from an ordinary spec, a capability record, a release, or an external tracker epic?
- What artifacts and lifecycle does the initiative itself need, and which fields are derived from member records?
- Can a spec belong to multiple initiatives, and how are membership changes, archived members, and links preserved?
- How should existing specs be adopted or split without rewriting history or silently changing accepted scope?
- How are shared decisions, requirement coverage, optional members, explicit dependencies, and suggested ordering represented without creating accidental coupling?
- How should combined verification, completion, cancellation, archival, and later scope changes work?
- How do concurrent work, reservations, status reporting, and project trackers interact with initiative membership?
- What is the smallest useful version that can be tested on a real multi-change feature without adding process to ordinary work?
