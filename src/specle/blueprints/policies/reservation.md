---
specle_version: "1.0.0"
specle_managed: true
---

# Spec reservations

A reservation records ongoing ownership of one spec. It is separate from a short operation lock, which coordinates bounded access to the reservation and spec files. Read-only inspection remains available to everyone. Reservations do not expire and do not establish that a session or agent is alive.

## Record and identity

Store the reservation at `.specle/specs/<spec-name>/.reservation.json`, ignored by Git. The spec's directory owns its record; do not maintain a separate reservation registry. A record contains:

```json
{
  "spec": "<spec-name>",
  "owner": {"id": "<session-id>", "host": "<host-name>"},
  "participants": [{"id": "<agent-id>"}],
  "created_at": 0
}
```

`spec` is the spec name, `owner.id` is the owning session identifier, `owner.host` is optional diagnostic information, `participants` is an array, and `created_at` is the acquisition time as Unix seconds. An empty participant array is valid. Use a host-provided session identifier when available; otherwise generate a unique identifier once for the session and retain it in the session context. Do not substitute a process ID or worktree path for a session identifier. If that identity is lost, a later session needs user-directed takeover rather than claiming to be the prior owner.

Agents delegated by the owning session participate by default. Pass the owner identity and reserved spec names in the delegation; record an agent identifier in `participants` when the host provides one and remove it when the delegated work ends. A participant acts on the owner's behalf and does not own the reservation independently. If no agent identifier is exposed, the delegation context supplies the owner's identity; do not fabricate an identifier. A separately opened session has its own session identity and does not inherit ownership solely because another session opened it.

## Acquisition and use

Before activation or resumption, acquire the spec's short operation lock and reread the record. If no reservation exists, create one for the current session; if the current session owns it, retain it. Apply the same acquisition when continuing an already active spec that has no reservation. Check every affected spec's reservation before a lifecycle mutation or before carrying out work on that spec; a delegated participant uses the owner's identity. Acquire all affected spec locks together when checking and updating multiple records, following the locking policy. Write records using a uniquely named ignored temporary file and atomic replacement. Release short locks before long work, delegation, user interaction or invoking another skill; reacquire and recheck before each bounded mutation.

If another session owns the reservation, stop and show the spec and owner. The user may explicitly direct takeover. Release the operation lock before asking, then reacquire it and reread the record; take ownership only if the record is unchanged from the one the user reviewed. If it changed, show the new state and obtain a fresh decision. A malformed or unreadable reservation requires user-directed repair; do not silently replace it. Never infer permission from elapsed time, apparent process state, Git state or a worktree.

## Pause, release and scope

Pausing retains each reserved spec's reservation. The owning session may resume it; a different session requires user-directed takeover before resuming. If the session explicitly releases a reservation, remove it under the spec lock after verifying ownership. Completion and cancellation check each owner's authority or obtain user direction and release the target and affected reservations only after archival succeeds. Keep the exact reservation data available through the archival operation. If archival fails, retain or restore each active spec's exact reservation before releasing its operation locks; report any restoration failure. After successful archival, remove the completed specs' reservation files from the active or archived location as appropriate. Preserve unrelated reservations and work.

Reservations coordinate participants that can see the same spec directory and short-lock domain. Separate worktrees with independent `.specle` directories do not share them. The CLI provides short locks but does not create, populate or manage reservations.
