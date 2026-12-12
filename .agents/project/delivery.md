# Delivery guidance

## Model

Use a shared upstream with branch-and-pull-request peer review.

## Conventions

- Delivery target branch: `main`; the configured Git remote is `origin`.
- Branch naming generally follows `<type>/<slug>`, with a slug that usually matches the spec. Standard type prefixes include `feature`, `chore`, `bugfix`, `spike`, `docs`, `release`, and `sync`; other appropriate types may also be used.
- Commit title and message format: `<type>: <short description of the change>`.
- Required pre-delivery checks: every project test must pass and local Specle review must approve the change. For a spike, implementation verification and review are not applicable; deliver its investigation records after the experimental disposition is recorded.
- Secret scanning: no separate delivery-time scanner is established; secrets must not be committed under `security.md`.
- Pull-request format: use the commit-title format for the pull-request title. Its body must contain these sections:
  - **Summary:** concise description of the change.
  - **Changes:** very brief list of what changed.
  - **Impact:** assessment of the impact of the changes.
  - **Notes:** optional items of interest to the reviewer. When a PR includes an active spec's `capabilities.md`, state that it is a proposed delta applied to `.specle/capability/` by `complete`, not a missing current-ledger edit.
  Do not include testing or verification detail; CI checks provide that evidence. Do not include bragging, gaslighting, or agent co-author trailers such as `Co-authored-by`.
- Final delivery event: the pull request is merged and the local `main` checkout is updated.
- Agent authority for external writes: agents may create branches, commit, push, create or update pull requests, merge approved pull requests, and synchronise local `main`; each external write still requires explicit user authorisation for the action.

## Change-request review handling

For pull-request triage, `resolve` acts on final recorded decisions only after any follow-up changes have been committed and pushed to the pull request. Local implementation, verification and review alone do not satisfy this condition. Until the follow-up commit is pushed, keep responses pending. If no follow-up changes are required, respond after triage without requiring a commit. Responding to comments is enabled for this project. Ask the user if they wish to resolve review threads.

- **Respond:** For each unresolved thread with an accept, vary, decline, defer, or duplicate decision, reply with the decision and a concise rationale or planned route. For deferred work, state that it will be addressed in a future change. Distinguish planned work from completed work. Apply recorded decisions to previously triaged threads without asking again, and avoid duplicate replies on retry.
- **Resolve:** If the user confirms, resolve each such thread after its response. Leave skipped or undecided threads open. Report failed responses or resolutions so they can be retried.
