# Verification notes

The full test suite passed with 688 tests and 7 skips. Ruff, formatting, type checking, Vale, CSpell, Markdownlint, blueprint validation and project validation passed. A fresh temporary project installed `capability-merge.md` matching the packaged blueprint. The pending sections for this change were added to the capability records while preserving the existing confirmed text.

Manual guidance inspection covered staging and refreshing per-change sections, default-branch delivery and intermediate merges, conflict handling and retry, closed unmerged work, cancellation, and existing documents without an addendum. Installed and blueprint copies match. These are instructional skill procedures; the checks do not exercise them end to end with an independent agent.

For the checkout and reset-sidecar corrections, blueprint and project validation, Vale, CSpell and Markdownlint passed; installed and blueprint copies match. Manual review checked that capability files use the checkout snapshot and collision procedure, and that cancellation cleans the target and sidecars it resets. The earlier full suite passed 688 tests with 7 skips before these guidance-only revisions; skills were not executed end to end.

For cancellation cleanup ordering, manual guidance review confirmed pending capability sections are removed before sidecar identifiers are erased and retained for retry on failure. Blueprint and project validation, Vale, CSpell and Markdownlint passed; installed and blueprint guidance match. The previous full suite passed 688 tests with 7 skips before this guidance-only correction; skill execution was not tested end to end.

For the cancellation checkout correction, manual guidance review confirmed cleaned capability files use checkout preservation, independent destination content is retained and removed sections must not be restored. Blueprint and project validation, Vale, CSpell and Markdownlint passed; installed and blueprint guidance match. The previous full suite passed 688 tests with 7 skips before this guidance-only correction; skill execution was not tested end to end.

For the cancellation identifier ordering correction, manual guidance review confirmed the target selector and sidecar identifiers remain until checkout preservation succeeds, before reset and unlinking. Blueprint and project validation, Vale, CSpell and Markdownlint passed; installed and blueprint copies match. The prior full suite passed 688 tests with 7 skips before this guidance-only correction; skill execution was not tested end to end.
