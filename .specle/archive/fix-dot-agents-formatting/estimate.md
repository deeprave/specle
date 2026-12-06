# Estimate: Fix agent document formatting

- **T-shirt size**: M
- **Breakdown**: New files (~1), modified files (~40–60 across blueprints, managed copies, formatter configuration, index generation and tests), estimated tasks (~5), and key risks: reconciling Prettier's Markdown wrapping and frontmatter defaults with the repository's no-hard-wrap policy; keeping source blueprints and installed output equivalent; and covering all installation, update and index-generation paths without widening formatter scope to host-project content.
- **Confidence**: Medium
- **Recommendation**: Create a technical design before task planning. The work crosses the packaged document inventory, its generation paths and a new formatter contract, but should remain one change if the formatter configuration can be kept narrowly scoped to managed resources. Surface any unavoidable conflict between Prettier and the no-hard-wrap rule before implementation.
- **Similar past work**: `document-validation` established source-documentation checks without linting installed output; `add-initial-steering` and `add-specle-changes-index` exercised managed installation and generated index behaviour.
