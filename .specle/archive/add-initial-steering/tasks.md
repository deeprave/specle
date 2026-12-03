# Tasks

- [x] 1. Add outcome-focused tests for fresh and existing root and shared instruction documents, partial directions, preservation, onboarding and repeat setup; implement the async initial bootstrap and error handling.
- [x] 2. Add behavioural tests for Claude evidence, root entrypoint preservation and absent indicators; implement Claude entrypoint creation during initial setup.
- [x] 3. Add behavioural tests for managed skill links during init and update, including no-op update, preserved destinations and symlinked parents; implement the shared async link operation without affecting dry-run or declined updates.
- [x] 4. Reconcile the packaged shared entrypoint, onboarding guidance and user documentation with the installed bootstrap behaviour.
- [x] 5. Verify the complete instruction chain and both installation paths, run project quality gates and Specle validation, and address any gaps.
- [x] 6. Preserve existing instruction symlinks and file permissions, recognise actual directions, and report decoding errors; add behavioural tests for each case.
- [x] 7. Install the packaged shared entrypoint when missing, and keep all bootstrap and Claude operations as a separate final phase after installation or update.
- [x] 8. Make the packaged entrypoint and detection explicitly prompt the user for onboarding, and test the installed blueprint outcome.
- [x] 9. Treat `.claude` as an indicator only when it is a directory, and exercise regular-file and other indicator outcomes.
- [x] 10. Distinguish affirmative directions from questions and other non-instructions, and test the resulting guidance as behaviour.
- [x] 11. Ignore Markdown comments and fenced examples when detecting existing directions; verify that visible guidance is added.
- [x] 12. Report unclosed Markdown fences and comments before appending missing instructions, preserving the document and verifying retry behaviour.
- [x] 13. Recognise only valid closing fences, with a behavioural regression case for a fence marker followed by text.
