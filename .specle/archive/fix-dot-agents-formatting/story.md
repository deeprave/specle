# Fix agent document formatting

## Problem

Specle-managed documents installed under `.agents/` can be mechanically rewritten by Prettier in a host Node.js project. Reported differences include the fenced onboarding marker example, YAML frontmatter quotation, nested list indentation, Markdown prose and list layout, and the generated skill index JSON. These rewrites create distracting changes to package-managed files.

## Outcome

Make the distributed blueprints and corresponding installed Specle-managed documents satisfy applicable Ruff and Prettier formatting conventions. Ensure generated JSON is produced in a form accepted by Prettier rather than requiring a manual rewrite after installation or index regeneration.

## Scope and boundaries

Cover managed Markdown and other formatter-relevant documents in `.agents/` and `src/specle/blueprints/`, and generated managed artifacts such as the skill index. Preserve document meaning, frontmatter data, managed skill behaviour, and project-owned or unmanaged content. Keep existing Python formatting and quality gates passing. Avoid imposing unrelated formatting changes on host projects.

The current project guidance prohibits hard-wrapping Markdown prose. Determine a Prettier configuration or other consistent approach that satisfies both the requested formatting checks and that guidance; identify any material conflict for user direction before implementation.

## Verification direction

Check the source blueprints and a fresh installed project, including regenerated index output, using the chosen formatter settings. Exercise the reported formatting cases and verify installation, update, index generation, existing documentation checks, Ruff, and the project test suite.
