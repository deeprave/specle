# Summary: Synchronize spec records through a skill

## Summary

Specle synchronizes pending spec and archive records through the `syncspecs` skill, using Git and the project's configured delivery policy.

## Outcome

Projects can deliver their spec inventory without tying synchronization to a particular hosting provider or command-line client.

## What changed

The skill previews inventory changes, delivers only spec and archive records, preserves unrelated work, and tracks pending change requests for later finalization. It checks for active work before delivery and uses project-selected integrations for remote operations. Spike activation uses its read-only preview.

The former `specle sync` command has been removed.
