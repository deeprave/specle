# Estimate: Improve the spec and capability commands

## T-shirt size

M

## Breakdown

- New files: 1 (`.specle/specs/README.md`).
- Modified files: ~6–8 across CLI parsing and dispatch, selected-spec or sidecar helpers, CLI tests, command and reviewer guidance, managed Design skill resources, and proposed capability records.
- Estimated tasks: 7 independently verifiable implementation and verification tasks.
- Key risks: preserving the explicit artifact and archived-spec behaviours while changing bare `spec`; correctly distinguishing valid, stale, malformed, and unreadable sidecar registry entries; applying the shared resolver only to optional spec arguments rather than capability or path arguments; preserving deterministic standard-artifact order for `--list`; keeping capability-listing and missing-artifact diagnostics actionable; and keeping installed and blueprint Design skill wording aligned.

## Confidence

High

## Recommendation

Proceed with a focused design. The work is bounded to the CLI, local state readers, and workflow guidance, but it changes an overloaded public command and introduces a shared resolution boundary. Design should enumerate every optional spec-taking command and define the tree, default-document, list, diagnostic output, reviewer guidance, and test-strategy constraints before task planning. Do not split the capability command from shared selection resolution: both are needed to remove the current bare-name ambiguity safely. Existing local implementation is evidence to verify during Build, not a basis for marking planning or implementation tasks complete.

## Similar past work

`improve-specle-status` previously changed a concise CLI status view while preserving sidecar and context reporting. It demonstrates the need for focused parser and output regression coverage, but it does not provide an implemented estimate artifact or a dependency for this change.
