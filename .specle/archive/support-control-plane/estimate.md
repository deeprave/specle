# Estimate: Shared Specle control plane

- **T-shirt size:** XL
- **Breakdown:** Approximately 3–6 new files, 40–70 modified files and 12–18 tasks. Shared path resolution affects the CLI, lifecycle records, locks, context, session registry, installation and many managed skills and their bundled copies.
- **Confidence:** Medium. The data-location split and user-specified fallback are clear, but the session-registry layout and interactions with existing session workflows require design.
- **Risks:** Resolving a linked worktree’s root binding and relative paths correctly; preserving non-Git fallback; resolving a complete path through symlinks; consistent paths across CLI and skills; cross-worktree operation locks and concurrent context updates; starting a new session with its own reservation; and preventing local selectors from leaking into the shared control directory.
- **Recommendation:** Design before task planning. Keep the work in one change unless design reveals independently useful boundaries that preserve compatibility. The session-registry contention investigation is separate and is not a prerequisite.
- **Similar past work:** `add-session-skill` established session registration; `add-spec-locking` introduced short operation locks; `add-spec-reservation` established skill-managed session ownership.
