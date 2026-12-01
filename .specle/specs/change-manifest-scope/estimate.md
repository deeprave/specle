# Estimate: Remove the manifest command

## T-shirt size

S

## Breakdown

Remove CLI parser registration and dispatch, the maintained blueprint manifest and its documentation, and update the local release skill. Retain the manifest-reading update consumers until the separate refactor. The principal risk is disturbing update or release behaviour when no manifest generation is available.

## Confidence

High.

## Recommendation

Proceed directly to the focused task plan; this S-sized change does not need a separate design.

## Similar past work

The existing parser, manifest implementation and release skill provide the relevant behaviour baseline.
