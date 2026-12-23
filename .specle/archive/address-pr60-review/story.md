# Address PR #60 review

Follow up the local branch delivery model with three minor updates accepted during the review of PR #60.

- Prevent an archival finalisation commit from accidentally including unrelated staged work; leave its handling to the user.
- Require applicable delivery evidence in the lifecycle policy, including for local-only delivery.
- Align the lifecycle overview, status table and diagrams with the configured final delivery event.

The issues are observable in the existing completion instructions and lifecycle documentation. The fix updates both blueprint and installed guidance where applicable. Verification checks the resulting workflow and project quality gates; literal documentation assertions are not appropriate regression tests.

The PR #61 follow-up also protects pre-existing staged changes before affected paths are staged, distinguishes local from PR completion evidence, and aligns shared agent guidance with the final delivery event.
