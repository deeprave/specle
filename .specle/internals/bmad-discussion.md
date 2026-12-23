# BMAD discussion and potential Specle improvements

This note records a discussion about BMAD-METHOD, Specle's direction, and possible improvements. These are ideas and observations for further exploration, not approved requirements or a commitment to redesign Specle.

## Context and perspective

Specle already has a strong general workflow shape: it is methodical, repeatable, and flexible, and caters for most current needs. It need not satisfy every use case. Selective improvements could nevertheless broaden its appeal and help it deal with more ambiguous work and larger initiatives.

A wholesale redesign is not the goal. BMAD's underlying philosophy may be more useful than directly copying its processes or terminology. Although Specle 1.x has reached version 1, it has not yet gained wide exposure, so breaking changes or changes to its approach should not be ruled out solely because of the version number. They should still be justified by their benefits and migration costs.

## What prompted the discussion

BMAD appears to use separately primed roles for different parts of development, with more brainstorming and ideation before planning and a distinct solutioning process after initial planning. Its older BMad Builder and Creative Intelligence Suite also raise questions about workflow customisation and structured creativity.

BMAD's current documentation distinguishes direct skills from specialist agent personas; loading a persona does not by itself imply a separate process or independent context. Its current workflows also allow small, clear work to follow a shorter path. Older descriptions use analysis, planning, solutioning, and implementation as distinct phases. Current documentation says Toolsmith replaces BMad Builder and Creative replaces the Creative Intelligence Suite; the older suite's specific discovery techniques remain worth considering on their own merits.

Sources: [BMAD skills and agents](https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/reference/skills-and-agents.md), [planning](https://docs.bmad-method.org/plan/plan-the-work/), [modules](https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/customize/add-modules.md), [Toolsmith](https://docs.bmad-method.org/toolsmith/toolsmith/), and [Creative Intelligence Suite](https://cis-docs.bmad-method.org/).

## Context windows and specialised agents

Long conversations can fill an agent's context with details that compete with the information needed for the current task. The user's experience is that Codex can stop frequently once its context is around 65% full, becoming reluctant to continue discussion or implementation that appears larger than the remaining capacity. Compaction often resolves this, but raises the concern that important context may be crowded out by less relevant detail. This is an observed experience, not a verified universal threshold or a measured diagnosis.

Breaking work into subagents offers a possible response: give each a fresh context, a role suited to its task, relevant project and change evidence, and a clear expected outcome. Different models and effort settings could be chosen for different kinds of work. This might also support independent critique and parallel investigation where those are useful. Benefits, costs, context loss, host capabilities, and actual independence need to be tested rather than assumed; separate personas in one conversation are not necessarily independent reviewers.

Specle must remain agent agnostic. Agent-specific instructions embedded in reusable Specle skills are undesirable. Project guidance could instead let the host agent decide whether and when to use subagents and, where supported and authorised, select their characteristics. Any design should account for hosts without delegation or model-selection capabilities and preserve a useful single-agent path. Handoffs should clearly identify the task, relevant evidence and decisions, constraints, authority, expected output, and any outstanding uncertainty.

## Potential roles across the workflow

The following are desired responsibilities and possible role boundaries, not a settled mapping to specific commands or agents.

- **Early product discovery and activation:** A product manager or designer with ideation capability should challenge what the proposed spec will do, for whom, and whether it is worth doing. The user wants consequential questions explored and resolved early, including questions left open after product-brief confirmation. Their experience is that activation currently tends to rephrase the user's input into requirements without enough questioning or evaluation. Investigate the actual division between `define`, `activate`, and the product brief before assigning a change to a specific stage.
- **Design:** An analyst should pull the relevant threads together into a coherent design focused on the change requirements, including material alternatives, trade-offs, and constraints where appropriate.
- **Tasks:** A lead engineer should turn the spec, requirements, and design into concrete, appropriately ordered implementation work.
- **Implementation:** A developer should carry out the work using the engineer's task breakdown, relevant context, and project practices.
- **Verification and review:** A critical, potentially adversarial reviewer should begin with change verification and route failures into triage, resolution, and revision as appropriate. The user's assessment is that the present review is not critical enough. Review should examine security, correctness, code quality, opportunities to share functionality, preference for generic and pure functions where appropriate, and other relevant perspectives. A strong model at high effort is desirable for this role. Multiple independent reviews could be compared or reconciled, potentially including a different agent or provider from those used for product design and development, such as Codex CLI, Claude Code, Kiro CLI, Junie, or Matilda, where available and appropriate. These examples are possibilities, not required integrations. Preserve clear evidence, independent review boundaries, and user-led triage where applicable.
- **Delivery and record keeping:** Routine actions may be suitable for lower-cost models and lower effort, provided they still follow the project's authority, lifecycle, and delivery rules. Model choice should not weaken required checks.

A role's label alone does not guarantee better work. Effective separation requires an appropriate brief, enough source context, explicit outputs, and a way to challenge unsupported conclusions. The scope and model choices should remain adaptable to the size, risk, and uncertainty of the work.

## Discovery, requirements, and solutioning

Specle's `define` already calls for repository evidence, overlap checks, and questions about material uncertainty. Its `design` already translates requirements into a technical design before task planning. BMAD's solutioning therefore overlaps with existing Specle design; a new mandatory phase is not automatically warranted.

The promising area is more deliberate exploration before the solution and scope are settled. An optional discovery process could establish the problem, stakeholders, evidence, and constraints; reframe the question; generate meaningfully different options, including doing nothing; separate assumptions from evidence; compare options against agreed criteria; and record decisions and open questions. It should be able to conclude with no change, a bounded spike, one or more specs, or further research. It should not force a workshop on a clear, small task or manufacture consensus.

Discovery can identify which uncertainty matters; a spike can then investigate a bounded question. Later design can compare viable technical approaches when the decision warrants it. These distinctions should be tested against actual Specle workflows rather than imposed as extra ceremony.

## Customisation and creative methods

Toolsmith suggests a way to help teams turn repeatable practices into skills or modules and validate them against real examples. Specle already has project guidance, steering, and reusable policies. A possible extension is a guided customisation and validation workflow that identifies the smallest suitable extension point, creates a reviewable project-owned change, checks references and lifecycle interactions, and tries it on representative work. Ownership, precedence, upgrades, and preservation of local customisations would need explicit treatment.

The older Creative Intelligence Suite suggests techniques for brainstorming, reframing, design thinking, innovation, and systematic problem solving. Selectively applying these during optional discovery may help users explore unfamiliar problems and lateral alternatives. The current Creative module has a broader creative-work focus, so it should not be assumed to be a direct replacement for every earlier product-discovery technique.

## Scalability and further investigation

Specialised context, discovery, and customisation may help Specle scale, but more agents and artifacts also add handoff overhead, duplicated context, inconsistent decisions, latency, and cost. Scaling should be assessed against specific bottlenecks rather than inferred from process complexity.

Promising experiments include trying optional discovery on an ambiguous real problem; testing a multi-change initiative for lost shared decisions, duplicated design, and coordination friction; comparing a fresh-context role against a single long-running session; assessing genuinely independent critical reviews; and prototyping guided customisation with validation. Evaluate useful outcomes, decision quality, handoff fidelity, human effort, time, and model costs. Preserve the lightweight path for work that does not need these measures.
