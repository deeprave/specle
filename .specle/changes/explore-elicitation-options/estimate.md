# Estimate: Explore elicitation options

## T-shirt size

L

## Breakdown

Investigate structured and conversational elicitation behaviour, calling-skill handoff and handback, and a possible `ask-user` prototype across the relevant available clients and agents. Compare results with bespoke decision-point implementations and document any unsupported or untested environments.

## Confidence

Medium: the user has supplied a concrete failure observation, but client capabilities and the cause remain to be established.

## Recommendation

Bound the investigation by its research effort and focus first on reproducing the disappearing prompt and testing whether a response reliably returns to the calling workflow. Treat a working shared skill as a conditional outcome rather than a predetermined implementation. The principal risk is consuming time and tokens without a viable result.

## Similar past work

The archived `add-triage-elicitation` change introduced the current triage elicitation and conversational fallback; the observed issue motivates this investigation.
