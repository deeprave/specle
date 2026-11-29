# Add triage elicitation

## Problem

Free-form triage prompts do not take advantage of clients that can present structured choices, and their wording does not clearly name the alternative path for a varied or discussed decision.

## Goal

Define a portable, client-capability-aware triage prompt: native elicitation when supported and a consistent textual fallback everywhere else.

## Direction

Keep triage's one-at-a-time decision flow and durable finding records unchanged. Standard choices are accept, decline, defer, and other; other collects a user-directed variation or discussion before anything is recorded. Document client elicitation as conditional capability use rather than a required protocol.

## Verification

Check the blueprint and installed triage guidance for the same structured-choice and fallback contract, validate lifecycle metadata, and run the repository quality gates.

## Reuse and portability

The interaction must be agent agnostic: use a host-provided structured question capability where available and otherwise ask in conversation. Design the question and response semantics so other skills can reuse them later. A shared `ask-user` skill is a possible follow-up if this approach proves useful; no host-independent function-call or return-value mechanism is assumed. The calling skill remains responsible for interpreting the user response and continuing its workflow.

## Accepted review clarification

Discussion leaves the finding undecided until the user explicitly decides; after addressing it, return to the decision prompt. A tool returning does not itself establish that the user submitted an answer. Use conversation if the structured interface cannot reliably obtain a response.
