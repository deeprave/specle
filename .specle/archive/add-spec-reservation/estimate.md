# Estimate: Spec reservations

- **Size:** L
- **Breakdown:** Approximately 1–3 new files, 15–25 modified files and 6–9 tasks. Work spans shared workflow guidance, activation and pause boundaries, delegated-agent participation, reservation conflicts and user-directed takeover.
- **Confidence:** Medium. Session and delegated-agent identity depend on host capabilities; the workflow must state what happens when an identity is unavailable.
- **Risks:** Safely coordinating reservation checks with short operation locks, retaining ownership through delegation, preventing silent takeover, and avoiding claims of cross-worktree coordination before shared storage exists.
- **Recommendation:** Design before tasks. Keep short locks separate from durable ownership and keep the reservation record inside each spec. No separate CLI reservation commands.
- **Similar past work:** `add-spec-locking` provides short-lived operation locks; `support-control-plane` explores later shared storage and is not a prerequisite.
