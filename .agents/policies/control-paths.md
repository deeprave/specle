---
specle_version: "1.1.0"
specle_managed: true
---

# Shared control directory

Run `specle paths` to resolve shared and local locations before working with Specle records. Interpret `.specle/changes/`, `.specle/archive/`, `.specle/capability/` and `.specle/context.json` in managed instructions as the corresponding paths in that output. The selected change and sidecar registries remain worktree-local. An explicit `.specle/specle.dir` in a worktree names the control directory itself; paths are resolved by the CLI. Do not append `.specle` to the returned control path. Apply existing short-lock and reservation policies to the resolved shared records.

Session associations are kept in ignored `sessions/<change>.json` files under the control directory. A change or standalone sidecar being activated registers its owning session; active sidecars attached to a change share that session association and retain their own reservations. Retain the association through pause, completion and cancellation; `session clean` removes unneeded associations during cleanup.
