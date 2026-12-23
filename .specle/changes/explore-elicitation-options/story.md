# Explore elicitation options

## Investigation

Determine whether Specle can reliably share user-decision elicitation across skills through a dedicated, agent-agnostic `ask-user` skill. A calling skill would provide a question and response options, including an open-ended option such as discuss, and receive the user’s actual response before continuing.

The existing triage skill attempts structured elicitation with a conversational fallback. In prior Codex use, the elicitation appeared but disappeared before the user responded; the precise cause and whether the current approach is incorrect remain unconfirmed. Investigate that observed behaviour rather than assuming a particular client or tool defect.

## Questions

- Is a dedicated `ask-user` skill viable as a handoff and handback between calling and called skills, with reliable persistence until the user responds?
- Is it worthwhile across agents and clients, including those with incomplete or unreliable structured elicitation support? Can a conversational fallback preserve the same decision semantics?
- Would a bespoke approach at each decision point be more reliable or more practical than a shared skill?
- Which clients and agents support each approach, what failure modes occur, and how should unsupported or unreliable structured prompts fall back?

## Assumptions and hypothesis

The shared skill might accept a self-contained question and options, present them using host capabilities when appropriate, and return a submitted response to the calling workflow. The fallback must accept open-ended discussion without treating an initial default, elapsed time or an unanswered prompt as a decision. Agent and client behaviour must be established through observation; no universal skill-invocation or return protocol is assumed.

The desired positive outcome is a working, transparent `ask-user` mechanism for clients with and without structured elicitation. Evaluate an experimental implementation or prototype if useful; the investigation does not imply production delivery. If the mechanism is not viable or its client coverage and fallback make it not worthwhile, document that finding and do not implement it merely to produce an artifact.

## Scope and risks

Start with the existing triage decision flow and the reported disappearing-prompt behaviour, then compare shared handoff with bespoke decision handling across relevant available agents and clients. Record what was actually exercised, limitations and recommendations; distinguish untested clients from failures.

The primary risk is spending time, resources and tokens without finding a viable solution. Client capabilities and the observed prompt behaviour may limit what can be established during the investigation.
