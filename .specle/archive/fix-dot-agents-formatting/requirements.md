# Requirements: Fix agent document formatting

## Context

Prettier in a Node.js host project can rewrite Specle-managed agent documents and generated JSON even when their meaning is unchanged. Ruff is already a project gate for Python, and the repository also applies Markdown document checks. The distributed sources and installed output need a consistent formatting contract.

## Requirements

1. Specle-managed documents in the blueprints and their corresponding installed `.agents/` output SHALL satisfy applicable Prettier formatting conventions for their file types and applicable Ruff checks for Python files.
2. Formatting SHALL account for the reported onboarding marker example, including a blank line immediately after `<!-- agents-onboard:start -->` inside its fenced Markdown block, YAML frontmatter quoting, nested numbered-list continuation indentation, Markdown prose and lists, and generated skill-index JSON.
3. Installation, update and index generation SHALL produce managed output that satisfies the chosen formatting checks without requiring a subsequent manual formatting pass. Initialisation SHALL create the formatted onboarding block, and update SHALL normalise the missing blank line only when the complete canonical fenced onboarding block is present, without rewriting unrelated user-authored guidance. Changes to generated JSON formatting SHALL preserve its data and consumer behaviour.
4. Formatting changes SHALL preserve document meaning, frontmatter values, lifecycle instructions and existing managed skill behaviour. Existing unmanaged or project-owned files SHALL not be reformatted merely because Specle is installed or updated.
5. The approach SHALL respect the repository instruction against hard-wrapping Markdown prose. If the desired Prettier convention cannot be satisfied under that instruction, surface the conflict for user direction rather than silently changing project policy.
6. Verification SHALL exercise formatted blueprints and freshly installed output, including the generated index, and run the applicable documentation, Ruff and Python quality gates.

## Boundaries

The change does not select a particular Prettier version, require a host project to install Prettier, or introduce a project-wide formatting policy for unrelated files. Those implementation choices require evidence and, where they materially affect users or the project, discussion during preparation.
