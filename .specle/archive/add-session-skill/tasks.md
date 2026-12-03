# Tasks

- [x] 1. Add the managed `session` skill and enum entry, with a portable direct-session workflow, verified base and committed-definition checks, collision handling and preservation of the original worktree.
- [x] 2. Document and implement the Codex desktop host hand-off, distinguishing pending, ready and failure responses, and add read-only `session list` using host-native enumeration; provide evidence-based manual host routes for Claude, Cursor and Antigravity, reporting missing metadata or unsupported hosts without inventing associations or a shared registry.
- [x] 3. Add behaviour-focused verification for base and definition checks, existing branches and worktrees, host support and failure/pending outcomes, and source-worktree preservation; exercise a real independent session only when specifically authorised.
- [x] 4. Synchronize the installed skill and index, update discovery documentation, and run blueprint and project quality gates.
- [x] 5. Add the ignored shared session registry and a common async-accessible interface with a cross-process lock held over read–modify–write and atomic replacement; verify concurrent process updates and use it for cross-client listing.
- [x] 6. Report worktree usability from Git state and implement explicit `session clean <spec-name>` for safely removing disposed worktrees and updating their registry entries, preserving work and conversations.

- [x] 7. Require the registered branch to match the actual checkout and a clean worktree before cleanup; preserve staged, unstaged, untracked and ignored work.
- [x] 8. Verify session workflow outcomes, including branch mismatch and dirty-worktree preservation, with focused skill-level exercises.

- [x] 9. Make cleanup remove only the inspected registry revision, preserving and reporting replacements or updates at the same worktree path; verify the race and normal cleanup behavior.
