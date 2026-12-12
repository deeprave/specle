# Estimate: Improve the spec and capability commands

## T-shirt size

M

## Breakdown

- New files: none expected.
- Modified files: ~4–6 across CLI parsing and dispatch, selected-spec or sidecar helpers, CLI tests, command documentation, and the proposed capability records.
- Estimated tasks: 5 independently verifiable implementation and verification tasks.
- Key risks: preserving the explicit artifact and archived-spec behaviours while changing bare `spec`; correctly distinguishing valid, stale, malformed, and unreadable sidecar registry entries; applying the shared resolver only to optional spec arguments rather than capability or path arguments; preserving deterministic standard-artifact order for `--list`; and keeping capability-listing and missing-artifact diagnostics actionable.

## Confidence

High

## Recommendation

Proceed with a focused design. The work is bounded to the CLI and local state readers, but it changes an overloaded public command and introduces a shared resolution boundary. Design should enumerate every optional spec-taking command and define the tree, default-document, list, and diagnostic output before task planning. Do not split the capability command from shared selection resolution: both are needed to remove the current bare-name ambiguity safely. Existing local implementation is evidence to verify during Build, not a basis for marking planning or implementation tasks complete.

## Similar past work

`improve-specle-status` previously changed a concise CLI status view while preserving sidecar and context reporting. It demonstrates the need for focused parser and output regression coverage, but it does not provide an implemented estimate artifact or a dependency for this change.
