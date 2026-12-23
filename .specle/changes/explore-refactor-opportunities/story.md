# Explore refactor opportunities

## Objective

Conduct an evidence-led search-and-rescue investigation of the production code and then the test suite. Identify concrete sites where restructuring would improve correctness, readability, maintainability, or behavioural confidence, and turn validated findings into narrowly scoped follow-up plans rather than making opportunistic edits during the investigation.

## Scope

The investigation proceeds in two ordered passes:

1. Production code: inspect `src/specle/` for duplication, unnecessary complexity, fragile workarounds, unclear ownership, avoidable coupling, inconsistent error handling, and design choices that should be replaced with a correct, simpler solution.
2. Tests: inspect `tests/` after the production pass, using the `pytest-maintenance` skill to identify repetition, fixture or assertion improvements, overly implementation-specific coverage, and tests that only assert absence, non-presence, or negative implementation detail instead of supported observable behaviour.

For every candidate, record evidence, the affected behaviour or maintenance cost, the smallest safe refactoring boundary, relevant behavioural invariants, and a recommendation: no action, a bounded refactor, or a separate bugfix/change where behaviour is actually defective.

## Boundaries

- This spike does not refactor production or test code directly.
- Preserve valid regression coverage; do not remove negative tests that establish a supported error contract, security boundary, or meaningful behavioural prohibition.
- Do not create a broad cleanup change. Produce independently actionable, narrowly scoped follow-up specs only for findings supported by repository evidence.
- Treat existing active specs as independent; do not absorb, block, or modify them.

## Assumptions and risks

- Code smell alone is not sufficient evidence for a change: each recommendation must name a concrete maintenance, correctness, or behavioural-confidence benefit.
- Test simplification may accidentally erase supported behaviour; compare proposed removals with documented contracts and public interfaces.
- The initial audit may reasonably conclude that some areas need no change.

## Expected outcome

Produce `findings.json` and `outcome.md` that prioritise evidence-backed opportunities, distinguish production and test findings, and name any resulting follow-up specs. Use `pytest-maintenance` during the test pass and preserve its relevant evidence in the outcome.
