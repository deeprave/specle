# Active Specle records

This directory contains durable records for active Specle work. A record describes work that is being planned, built, reviewed, or delivered; it is not itself a statement that every proposed outcome is already part of the project.

## Capability proposals

An active change may contain `capabilities.md`. That file is a proposed delta to the current capability ledger, not a replacement for it. Review the proposal as part of the change, but do not request a matching edit to the current ledger merely because the proposal appears in a pull request.

The current ledger is `.specle/capability/`. `complete` applies a delivered change's capability proposal after its delivery is finalised. This keeps proposed behaviour distinct from established project behaviour until the change has completed its lifecycle.

## Review scope

Review the implementation and the active change artifacts included by the delivery. Other active records may be unrelated queued or concurrent work; do not infer delivery scope from their presence alone.
