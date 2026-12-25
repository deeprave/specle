---
specle_version: "1.0.0"
specle_managed: true
---

# Delivery policy

Specle separates local implementation quality from the event that delivers work to a shared repository or its users. This document describes portable delivery models; `.agents/project/delivery.md` selects a model and records that project's conventions.

## Portable models

### Local-only Git

Git is local to the project. A successful local review makes work `approved`. The applicable `commit` operation records the implementation commit as the delivery event and moves the work to `committed`. `complete` finalises the record; `sync` archives it separately. Completion does not create PR-shaped completion evidence.

### Local branch

Work is committed and reviewed on a recorded local delivery branch. `complete` finalises the delivery and merges the delivery branch into the configured local target branch; `sync` archives the change separately. The local merge is the delivery event; no pull request or upstream is required.

### Local branch with upstream

Use the same local branch and merge workflow, then push the merged target to its configured upstream. The successful push is the shared-delivery event. If the push fails, retain the selection and resume the missing push through `complete` without repeating the merge or changing an archived record.

### Shared upstream, direct to the delivery branch

Git has a shared upstream, but work is committed directly to the configured delivery branch without peer review. A successful local review makes work `approved`. The applicable `commit` operation creates or updates the authorised shared-upstream implementation commit, records that delivery event, and moves the work to `committed`. `complete` finalises the record without creating PR-shaped completion evidence; `sync` archives it separately.

### Shared upstream, branch and pull request

Git has a shared upstream and work is delivered through a branch and reviewable pull request or equivalent change request. A successful local review makes work `approved`. The `commit` operation creates or updates the approved branch delivery and records it as `committed`. The first `complete` records completion, requests auto-merge where permitted and can release the matching selection while the request remains unmerged. The primary worktree returns to main; a linked worktree detaches at the current upstream main commit for reuse. Later named completion confirms the merge and synchronises the current checkout without displacing other selected work. `sync` can discover and finalise eligible merged deliveries, then archives the record separately; completion does not require an additional archival commit or recovery PR.

## Policy boundary

Projects record their selected model and confirmed local policy in `.agents/project/delivery.md`. That document may define another model and may cover delivery branch, branch naming, commit title and message conventions, required checks, secret scanning, pull-request format or templates, the final delivery event, and authority for agent-performed external writes.

Unknown policy remains explicitly unestablished. Skills must not infer it from the available client, repository host, branch name, or a user mentioning a generic workflow.

## Lifecycle meanings

- `approved` means the local Specle review passed. It is not evidence that shared delivery or peer review is finished.
- `committed` means the implementation commit and applicable delivery evidence are recorded. It remains addressable for feedback until archival finalisation; the configured final delivery event may still be pending.
- `complete` means completion has been recorded. A branch-and-PR delivery can still need finalisation. Until `.completed.json` exists, the change can be reactivated at `complete` and triaged regardless of the original PR state; follow-up uses a fresh delivery and separate PR. After that file exists, activation is closed and further work requires a separate change or bugfix. A later explicit `complete` may resume an outstanding local merge or push, or inspect the original PR and synchronise after merge. `sync` moves eligible terminal records to the archive.
- `cancelled` means the record intentionally ended without asserting delivery; `sync` archives it separately. It does not undo existing commits, branches, pull requests, merges, or published work.

External writes require both project policy and explicit user authorisation. A skill may provide exact instructions when either is absent.
