---
name: migrate-from-v1
specle_managed: true
specle_version: "1.0.0"
specle_group: Setup
description: Convert managed version 1 change records to the current terminology.
usage: Use after an update reports that version 1 change records need migration.
---

# Migrate version 1 change records

Read the `migration-from-v1` policy and the operation-locks workflow before starting. This temporary skill processes managed records only. Do not read or modify unrelated user-owned content.

Ensure that the worktree has no selected change or active sidecars. Resolve the shared control directory and inspect the names and managed artifacts of change directories in both its `specs` and `changes` collections and its archive. Ignore hidden entries. A record in `changes` still containing `spec.md` is an interrupted conversion and must be processed normally. Skip records already converted; report directories with neither overview for user repair.

For each change, acquire the applicable collection and change locks together, then reread the record. Read its `status.json` and `spec.md` and any other managed record data needed to perform the conversion. If required data is unreadable, malformed, missing or conflicts with an existing destination, report the individual change and leave it for user repair; release its locks and continue with the next record. Never overwrite another record or change its name.

When the old kind is `change`, classify its primary intent as `feature`, `tooling` or `chore` from its overview; use `feature` when the intent is ambiguous. Atomically update the managed status with that kind and preserve its other lifecycle data. Preserve the established kind of a sidecar, release or spike. Keep the record's name and identity, and do not rewrite unrelated content. For an active record still in `specs`, move its directory into `changes` under the same name. For an archived record, retain its archive location. Rename `spec.md` to `story.md` only after all other conversion steps for that record succeed; this is the completion indicator. Release the locks before proceeding to the next change.

After processing every available record, run `specle validate <worktree-root>`. Report records needing repair and leave migration guidance installed while conversion remains incomplete. On successful validation, the command retires the temporary migration guidance; no second update is required.
