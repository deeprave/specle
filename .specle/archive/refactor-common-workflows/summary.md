# Summary: Common managed workflows

## Summary

Specle skills now share reusable workflow documents for common procedures, with a managed policy that explains how agents locate them.

## Outcome

Skills retain their existing entry points and task-specific decisions while following consistent guidance for shared work.

## What changed

Specle installs, updates and validates managed workflow documents alongside skills and policies. Workflow references resolve relative to their policy, so the same convention works for project and global installations. Project-owned content remains protected.

## Key decisions and limits

Policies remain responsible for shared rules; workflows describe procedures. Existing lifecycle, reservation, locking and delivery boundaries remain with their callers.
