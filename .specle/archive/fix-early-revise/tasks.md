# Tasks: Fix early revision

- [x] 1. Add failing lifecycle-guidance regression coverage for the early activation confirmation and pre-build revision path. Files: `tests/test_lifecycle.py`, `tests/test_delivery_guidance.py` or the relevant skill-contract tests.
  - [x] 1.1 Assert that normal activation routes through `explain` before automatic planning.
  - [x] 1.2 Assert that revision accepts and correctly routes definition/requirements, estimated, designed, planned and distilled active normal changes.

- [x] 2. Implement the early explanation-and-confirmation boundary. Files: `.agents/skills/activate/SKILL.md`, `src/specle/blueprints/skills/activate/SKILL.md`, `.agents/skills/explain/SKILL.md`, `src/specle/blueprints/skills/explain/SKILL.md`.
  - [x] 2.1 Preserve Build’s separate pre-implementation alignment confirmation.
  - [x] 2.2 Require confirmation before estimate, design, task planning or distillation starts.

- [x] 3. Implement valid pre-build revision lifecycle handling. Files: `.agents/skills/revise/SKILL.md`, `src/specle/blueprints/skills/revise/SKILL.md`, `.agents/policies/lifecycle.md`, `src/specle/blueprints/policies/lifecycle.md`.
  - [x] 3.1 Permit revision from every active pre-build normal-change state and return the record to `defined` for planning.
  - [x] 3.2 Preserve definition/requirements, estimate, design, task and capability artifacts for reconciliation, then require the preparation chain and re-distillation before Build resumes.

- [x] 4. Run focused lifecycle regression coverage and established quality gates. Files: affected tests and project tooling.

- [x] 5. Correct post-revision continuation. Files: revise skills, lifecycle policy and regression coverage.
  - [x] 5.1 Resume selected normal changes at estimate without activation or a repeated explanation.
  - [x] 5.2 Resume revised sidecars at planned then distillation.
