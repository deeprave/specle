# Estimate: Add triage elicitation

## T-shirt size

S

## Breakdown

- Modified files: the installed and blueprint triage skills; potentially shared guidance if warranted by the implementation.
- New files: none required for the initial triage capability.
- Estimated tasks: two focused guidance updates.
- Key risk: hosts differ in their question capabilities and skill invocation semantics; the user must remain able to answer in ordinary conversation.

## Confidence

Medium. The portable fallback is straightforward, but actual host support varies.

## Recommendation

Implement triage first with reusable, host-neutral semantics. Consider extracting a shared `ask-user` skill after the interaction is proven. S-sized work proceeds directly to tasks.
