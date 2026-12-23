# Model and effort selection for Specle

This note records ideas for future exploration, not approved Specle policy or a fixed model ranking. It complements [the BMAD discussion](bmad-discussion.md).

## The problem

Different activities benefit from different capabilities, reasoning effort, context, and degrees of independence. Product discovery and critical review can require strong judgment; routine record keeping may not. Fresh context and a focused brief can also help avoid crowding relevant information out of a long-running conversation.

Specle is a static, agent-agnostic product. Specific model names, effort labels, prices, context limits, and provider capabilities change, and differ across agentic clients and installations. Specle skills and project policy should not prescribe fixed model or effort names. Instead, they should describe what an activity needs and let the host discover and map available options at execution time, within project guidance and user authority. A useful workflow must still work when the host cannot inspect or select models, change effort, or delegate.

This is intended to extend beyond Codex to other clients and providers. The means of discovery, selection, delegation, and independent review must be considered per client; the discussion does not assume any particular integration exists.

## Describe needs rather than products

A possible selection vocabulary could describe several independent dimensions rather than collapse them into a single rank:

- **Capabilities:** creative exploration and reframing; interactive product discovery; research and evidence synthesis; technical design; implementation; adversarial review; visual understanding; or routine structured execution.
- **Judgment and reasoning demand:** routine, substantive, or demanding, with further escalation for unusually complex, uncertain, consequential, or interconnected decisions. These are semantic classes, not names of provider effort settings.
- **Interaction:** conversational responsiveness versus longer autonomous analysis; required tools and access; expected output and relevant context.
- **Independence:** whether a fresh context, a separate reviewer, multiple independent perspectives, or a different provider would materially help. A persona alone does not establish independence.
- **Practical constraints:** availability, permissions, privacy and data handling, cost, latency, context capacity, and project or user preferences.

A host could translate these requirements into the models, effort settings, and delegation mechanisms it actually offers. Capability claims should be treated as provisional: a stronger or higher-effort model does not automatically produce more creative or more independent work. Avoid inventing a precise universal conversion between semantic classes and provider settings.

## Candidate roles and selection intent

| Activity | Desired characteristics | Initial selection intent |
| --- | --- | --- |
| Brainstorming and reframing | Conversational, imaginative, able to generate distinct perspectives without prematurely converging | Responsive general capability with substantive judgment; seek varied prompts or perspectives when useful |
| Product discovery | Curious, evidence-led, prepared to challenge the problem, value, assumptions, and proposed scope | Strong interactive judgment for ambiguity and consequential decisions |
| Evaluating options and design | Synthesises requirements, evidence, trade-offs, constraints, and downstream effects | Strong analytical and technical capability; increase reasoning resources when trade-offs are complex |
| Implementation planning | Turns an agreed design into coherent, ordered, verifiable tasks | Technical and organisational capability appropriate to the complexity of the work |
| Implementation | Produces and verifies changes with relevant repository and tool context | Coding and tool-use capability matched to the task's difficulty |
| Verification and review | Critical, evidence-seeking, able to investigate correctness, security, and other relevant risks | Strong review capability; consider fresh context and independent or cross-provider review where warranted and supported |
| Delivery and record keeping | Reliable execution of established, bounded steps and project rules | Efficient routine capability, retaining all applicable checks and authority boundaries |

These roles are conceptual, not mandatory agent personas, separate processes, or a replacement for Specle's existing lifecycle. The correct requirements depend on the specific task: a difficult delivery problem may require more judgment, and a simple implementation may need less.

## Creative work in practice

Separate divergent exploration from convergent evaluation when this is useful. First explore different framings and materially distinct ideas without demanding immediate ranking. Then assess the promising ideas against user needs, evidence, constraints, risks, and the option of doing nothing. For consequential questions, separate briefs or independent reviews may reveal perspectives a single conversation misses; their value should be measured against additional latency and cost.

The `superpowers:brainstorming` skill is a useful reference for questioning, considering alternatives, and playing back an evolving understanding. Its tendency to create documents inside the project, and its own approval and planning workflow, are unwelcome for this purpose. Borrow techniques selectively rather than import its file locations, mandatory artifacts, or lifecycle. Domain modelling and technical interface exploration provide useful narrower perspectives. The older BMAD Creative Intelligence Suite is a source of techniques to evaluate, not a tested dependency or a requirement to adopt its workflows.

## Runtime selection and graceful fallback

An eventual design could have the executing agent identify the task's needs, inspect the client's actual available capabilities and project guidance, choose an appropriate permitted option, and report material limitations or fallback choices. Where selection or delegation is unavailable, continue with the current agent and adapt the brief, context, scope, and review process. Do not claim that a different model, independent agent, or effort setting was used unless it actually was.

Project guidance might express preferences, budgets, privacy constraints, independence expectations, and permitted clients without embedding brittle model identifiers in portable skills. Determine whether project-local mappings can ever be useful as explicitly user-maintained, optional client configuration; they must not become assumed universal policy. Resolve precedence, user control, discovery mechanisms, and safe handling of unavailable options during design.

## Codex example from this discussion

At the time of the discussion, the available Codex subagent list included GPT-6.3 Astra and GPT-6.2 Sol. A provisional suggestion was Astra at high effort for consequential discovery, Astra at higher effort for difficult trade-offs, and Sol at medium effort for ordinary brainstorming. These are time-sensitive examples and hypotheses, not portable requirements, verified creativity rankings, or a promise that other clients expose the same choices. Model and effort availability should be checked live.

## Questions to investigate

- What minimum capability vocabulary is useful across providers without creating a brittle taxonomy?
- How can a client report available models, effort controls, tools, and delegation without guessing?
- How should project preferences, cost limits, confidentiality, and explicit user instructions interact?
- When does independent review or a different provider improve outcomes enough to justify its cost?
- What task context and evidence must survive each handoff, and how is fidelity checked?
- How should a host proceed when it cannot select models or create subagents?
- How can representative discovery, design, implementation, and review tasks evaluate outcome quality, diversity, latency, cost, and reliability over time?
