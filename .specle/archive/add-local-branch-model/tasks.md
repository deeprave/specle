# Tasks: Add local branch model

- [x] 1. Define local-branch and local-branch-with-upstream delivery policy and configuration, retaining the existing models and explicit authority boundaries (`.agents/policies/delivery.md`, packaged policy and project guidance).
- [x] 2. Support recording and validating local delivery branch and implementation commit evidence, including correction loops, without PR fields or schema version changes (delivery skills and `src/specle/lifecycle.py`).
- [x] 3. Extend completion to archive on the recorded branch before a normal local target merge, with branch guards, conflict handling and user-directed handling of obstructing tracked work (completion skill and lifecycle policy copies).
- [x] 4. Support the configured upstream variant and resumption after a failed push without re-merging or rewriting archived records, clearing only the matching selector after the final delivery event (completion skill and lifecycle policy copies).
- [x] 5. Align lifecycle and delivery documentation and other affected skills with both models, preserving existing PR and direct-delivery behaviour (packaged and installed guidance, `docs/LIFECYCLE.md`).
- [x] 6. Offer both local-branch models during onboarding and audit the project overlay against onboarding topics (`.agents/skills/onboard/SKILL.md`, packaged onboarding skill and `.agents/project/`).
- [x] 7. Clarify activation selector cleanup wording for local merge and upstream push in the installed and packaged activate skills (`.agents/skills/activate/SKILL.md`, packaged skill).
