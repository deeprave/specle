# Estimate: complete a change without keeping it current

- **Size:** L
- **Expected changes:** approximately 12–20 existing skill, policy, lifecycle, documentation and test files; 1–3 planning or test files; approximately 8–12 tasks.
- **Confidence:** Medium.
- **Risks:** Releasing a selected change while its PR remains open affects activation, delivery identity, sidecars, session ownership, named completion and sync. Rebasing an active checkout or updating main in another worktree can conflict with user work. Existing `.completed.json` and deferred archival already cover part of the original broader proposal.
- **Recommendation:** Produce an explicit design before implementation. Reuse delivered completion and sync behaviour, and examine the remaining overlap with `add-completeless-support` without treating it as a dependency or declaring it obsolete. Test supported delivery behaviour and preserve user work.
- **Related work:** `add-completeless-support`; archived `support-control-plane` and `add-pause-and-resume`; `extend-indie-review-targets` completion.
