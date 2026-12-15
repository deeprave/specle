# Proposed capability changes

## Updated: Spec lifecycle and planning

Update the `Confirm implementation` scenario in `Prepare a normal change`: apply the configured pre-build confirmation to first Build entry, identified by the absence of `first_build_at`. When valid numeric first-Build evidence exists, corrective Build re-entry does not repeat the routine alignment confirmation. Preserve the timestamp and all material-decision, review and delivery safeguards. Report malformed first-Build evidence as a status-record defect.

## Updated: Review and triage

When every finding in the current triage scope is declined and no follow-up or review-response action remains, triage records its decisions and summary and continues to verification without a separate resolve step. Other dispositions and pending actions retain their applicable routes.
