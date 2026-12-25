# Stage capability changes until delivery

Capability records describe delivered project behaviour, but developers also need to see capability changes from work that has not yet reached the default branch. Keep the confirmed capability text intact and add per-change pending sections describing proposed additions, modifications, removals and conflicts. Existing text without an addendum remains confirmed.

A reusable capability merge workflow coordinates staging and reconciliation across the skills that need it. Delivery directly to the default branch becomes eligible for reconciliation after the configured delivery succeeds; branch work becomes eligible when it reaches the default branch, not merely an intermediate branch. At that point reconcile the relevant pending section against current confirmed capability text and other staged work, resolve conflicts, and remove that pending section only after successful reconciliation. Changes may be delivered incrementally.

An unmerged or closed branch must not be represented as confirmed. Keep its pending section while the change remains active; remove it if the change is cancelled. Stage only what is actually implemented and update the section as the work changes. Follow-up can revise its pending section; preserve other changes' pending sections and report uncertain or conflicting outcomes for discussion. Continue to use `complete` and `sync` as currently defined, with `sync` responsible for archival. A change belongs to one project and one repository.

The earlier completion-model migration has been superseded by delivered completion and sync work. This change does not add a separate archive skill, a legacy archival preference, multi-repository delivery evidence, or proposal-digest and application-ledger machinery.
