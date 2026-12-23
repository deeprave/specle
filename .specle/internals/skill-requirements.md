# Potential Specle discovery and design skills

This note records ideas for further exploration, not approved specifications or a commitment to implement every proposed skill. It complements [the BMAD discussion](bmad-discussion.md) and [model-selection ideas](model-selection.md).

## Intent

Develop Specle-native skills that adopt useful methods from existing skills and BMAD's Creative module and older Creative Intelligence Suite, while adapting them to Specle's agent-agnostic, lightweight, change-driven workflow. Specle already has a sound overall workflow; these skills should extend it where useful rather than require a wholesale redesign.

Existing skills can be useful sources of ideas without being suitable dependencies or workflows to copy wholesale. In particular, the user finds Superpowers' propensity to create documents within the project unfriendly. A Specle skill should not create project files, impose an unrelated directory layout, commit documents, or introduce approval gates merely because a source workflow does so. Establish whether an output should be conversational, recorded in a Specle artifact, or written elsewhere from the user's request and applicable Specle workflow. Record important decisions when useful, with a clear destination and purpose.

Skills should scale their depth to the problem, distinguish evidence from assumptions and ideas, challenge the user constructively, and support a decision to stop or do nothing. They should cooperate with Specle's existing lifecycle and project guidance without forcing every change through a workshop. Model, effort, and delegation requirements should be expressed as capabilities and judgment needs rather than fixed provider-specific names; see the model-selection note.

## Candidate skills

### Brainstorming

Facilitate exploration of an opportunity or problem before committing to a solution. Challenge the framing, intended users, expected value, assumptions, and whether the work is worth doing. Use appropriate divergent techniques to generate genuinely different approaches, including doing nothing, before converging on options and trade-offs. Surface unresolved questions and distinguish user decisions from agent suggestions. The result might be a conversation, a decision, further research, a spike, or one or more proposed specs; it need not result in implementation.

### Domain modelling

Help people discover and refine domain concepts, language, relationships, boundaries, invariants, and consequential scenarios. Challenge ambiguous or conflicting terminology and compare claims with relevant repository evidence. Explore alternative models and record settled decisions only in an appropriate user-requested or workflow-owned location. Avoid assuming that every project needs a new glossary or architecture decision record.

### Codebase design

Explore the design of existing or proposed code against requirements and current architecture. Consider interfaces, responsibilities, cohesion, reuse, seams, testability, and meaningful alternative designs. Examine whether generic or pure functions help in context without treating them as universal rules. Ground recommendations in actual callers and constraints, and explain trade-offs. This could complement existing Specle design and review skills; its scope and invocation need investigation.

### Algorithmic analysis

Provide a focused way to reason about algorithms and data structures where warranted: clarify the problem and assumptions, compare viable approaches, examine correctness and edge cases, and assess time, space, and practical operational costs. Consider empirical measurement when it is useful and feasible. Match the depth to the task and avoid introducing theoretical analysis as ceremony for straightforward code. Determine how this capability relates to design, implementation, verification, and review.

### Other creative and discovery capabilities

Investigate techniques from BMAD Creative and the older Creative Intelligence Suite, including problem reframing, lateral thinking, human-centred discovery, systematic diagnosis, and innovation or opportunity assessment. Evaluate which techniques fill real gaps in Specle and whether they belong in existing skills, a shared reference, optional modes, or separate skills. Do not assume the current Creative module and retired CIS offer identical workflows. Retain the ability to question an idea's value or conclude that no change is justified.

## Design questions

- Which capabilities deserve independent skills, and which are techniques or references shared by other skills?
- How should discovery lead into `define`, a spike, design, or no tracked change without forcing artifacts prematurely?
- What should be recorded, where, and under whose authority, especially when the session is exploratory?
- When should a fresh-context or independent agent be used, and how should relevant evidence and decisions be handed off across client capabilities?
- How should the skills adapt to work of different size, uncertainty, and consequence while keeping ordinary changes lightweight?
- How can we test the skills on representative work for quality of questioning, diversity of options, grounding, useful challenge, and unwanted side effects?

Research existing skills and BMAD techniques before defining implementations. Compare them with current Specle skills and project guidance, identify overlap, and trial promising approaches on real examples before deciding their final shape.
