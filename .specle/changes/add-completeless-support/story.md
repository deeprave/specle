# Add completeless delivery support

Specle currently treats archival finalisation as mandatory pull-request completion. That requires a follow-up archive commit on the implementation pull request, which can dismiss approvals or otherwise create friction when the implementation has already been reviewed.

Keep `committed` as the active, non-terminal record of a successful implementation delivery. A commit records repository-scoped delivery evidence and pushes or updates its pull or merge request when applicable, but never requests auto-merge. Corrective delivery after triage, revision, verification, and review returns the same record to `committed` without losing earlier evidence.

Delivery evidence is repository-scoped and newest-first: a spec can affect multiple repositories, and each repository can retain multiple related branches and requests. `complete`, `activate`, and `archive` choose explicit evidence in the relevant repository; identifiers are validated and handled only as data.

`complete` becomes an explicit “complete for now” operation for every supported delivery model. It checks a branch-and-request delivery, asks before merging an eligible request, and otherwise evaluates the model's recorded final-delivery evidence. It always releases the selected spec safely back to the configured default branch and its upstream. On confirmed final delivery, it applies an intact distilled capability proposal and removes fulfilled dependencies. It does not archive by default. A later `activate` may reopen only a committed record whose request is still open; merged work requires a separate follow-up spec.

Archival becomes separate. `archive` accepts only a non-current committed record. It rejects an open request without mutation; on a closed unmerged request, it asks for cancellation confirmation then transfers resumably to `cancel`, retaining delivery evidence. On confirmed final delivery, it creates the terminal `complete` archive record locally. `syncspecs` alone delivers accumulated spec and archive inventory changes.

`distil` solely owns `capabilities.md` and records its digest. Completion verifies that digest before capability application; any mismatch stops for `revise` and normal planning replay. Capability action ordering and conflict recovery are deferred to `refactor-specle-validate`.

Onboarding records whether a project opts into legacy completion archival. The default, including an existing project with no recorded preference, is opt-out; the absence must remain visible as migration guidance. In legacy mode, complete delegates through `archive` and then the normal `syncspecs` delivery path rather than implementing separate archival logic.

This is a deliberate breaking workflow change, not an API compatibility break. Documentation must explain the new committed-for-now default, explicit completion and archive operations, and legacy opt-in.

## Verification direction

Exercise all delivery models, initial and corrective committed delivery, repository-scoped evidence histories, safe evidence validation, complete before and after merge, confirmation-gated merge, unavailable integrations, safe selection release and branch synchronisation, open-request reactivation, merged-request rejection, digest mismatch rejection, non-current archive routing, resumable closed-unmerged cancellation hand-off, confirmed-final-delivery archival, syncspecs delivery, and text/JSON/CSV/Markdown reporting.
