---
specle_version: "1.0.0"
specle_managed: true
---

# Change reservations

A reservation records ongoing ownership of one change. It is separate from a short operation lock, which coordinates bounded access to the reservation and change files. Read-only inspection remains available to everyone. Reservations do not expire and do not establish that a session or agent is alive.

## Record and identity

Store the reservation at `.specle/changes/<change-name>/.reservation.json`, ignored by Git. The change's directory owns its record; do not maintain a separate reservation registry. A record contains:

```json
{
  "spec": "<change-name>",
  "owner": {"id": "<session-id>", "host": "<host-name>"},
  "participants": [{"id": "<agent-id>"}],
  "created_at": 0
}
```

`spec` is the change name, `owner.id` is the owning session identifier, `owner.host` is optional diagnostic information, `participants` is an array, and `created_at` is the acquisition time as Unix seconds. An empty participant array is valid. Use the existing Specle session identifier, or generate a unique identifier once for the session and retain it in the session context. The identifier is independent of client conversation identifiers and remains stable when switching clients. Do not substitute a process ID or worktree path for a session identifier. If that identity is lost, a later session needs user-directed takeover rather than claiming to be the prior owner.

Agents delegated by the owning session participate by default. Pass the owner identity and reserved change names in the delegation; record an agent identifier in `participants` when the host provides one and remove it when the delegated work ends. A participant acts on the owner's behalf and does not own the reservation independently. If no agent identifier is exposed, the delegation context supplies the owner's identity; do not fabricate an identifier. A separately opened session has its own session identity and does not inherit ownership solely because another session opened it.

## Acquisition and use

Before a change-mutating operation, use `specle project check <change-name>` for the target and each related existing change the operation will mutate. A foreign, unknown or unreadable owner blocks the operation before records, selections, worktrees, delivery or external systems are changed. Recheck under the applicable change locks before bounded mutations; a local selector is not proof of ownership. Explicit cross-project creation of a new, unselected definition is the exception and does not acquire a target reservation.

Before activation or resumption, acquire the change's short operation lock and reread the record. If no reservation exists, create one for the current session; if the current session owns it, retain it. Apply the same acquisition when continuing an already active change that has no reservation. Check every affected change's reservation before a lifecycle mutation or before carrying out work on that change; a delegated participant uses the owner's identity. Acquire all affected change locks together when checking and updating multiple records, following the locking policy. Write records using a uniquely named ignored temporary file and atomic replacement. Release short locks before long work, delegation, user interaction or invoking another skill; reacquire and recheck before each bounded mutation.

If another session owns the reservation, stop and show the change and owner. The user may explicitly direct takeover. Release the operation lock before asking, then reacquire it and reread the record; take ownership only if the record is unchanged from the one the user reviewed. If it changed, show the new state and obtain a fresh decision. A malformed or unreadable reservation requires user-directed repair; do not silently replace it. Never infer permission from elapsed time, apparent process state, Git state or a worktree.

## Pause, release and scope

Pausing retains each reserved change's reservation. The owning session may resume it; a different session requires user-directed takeover before resuming. If the session explicitly releases a reservation, remove it under the change lock after verifying ownership. Completion and cancellation check each owner's authority or obtain user direction and release the target and affected reservations only after the respective lifecycle operation succeeds and the session no longer works on those changes. Archival is performed later by `sync`; it checks applicable reservations before mutating affected changes and preserves unrelated reservations. Preserve unrelated reservations and work.

Reservations coordinate participants that can see the same change directory and short-lock domain. Separate worktrees with independent `.specle` directories do not share them. The CLI provides short locks but does not create, populate or manage reservations.
