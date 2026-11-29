# Estimate: Add local branch model

- **T-shirt size:** L
- **Breakdown:** Multiple delivery and lifecycle skill and policy updates, runtime evidence handling, documentation and focused behavioural coverage; approximately five to seven implementation tasks.
- **Key risks:** Preserving work during local merge and checkout, distinguishing local finalisation from upstream push, and safely resuming after a failed push without modifying immutable archives.
- **Confidence:** Medium.
- **Recommendation:** Resolve the worktree and recovery architecture before task planning. The local-branch and upstream-push variants share a delivery model and can be designed together.
- **Similar past work:** `allow-sidecar-activation` and `add-specle-status` cover delivery finalisation and Git worktree state.
