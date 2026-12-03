# Display Specle artifacts

## Problem

Specle has no direct command for viewing an individual spec document or capability record.

## Intended outcome

Add `specle spec` to display a spec's spec, requirements, design, `capabilities.md` proposal, tasks or status, and to display a named current capability document when no artifact option is supplied. For artifact options an omitted spec name selects the current spec; the bare name form identifies a current capability. Spec documents and capability records are displayed as stored; status is presented as YAML. Report missing or unreadable records clearly, preserve the worktree, and reuse existing paths and record interfaces where appropriate.

Named specs can be active or archived; use a generic direct location function that checks the exact name in both locations and reports a duplicate, without taking an inventory snapshot or scanning for case-fold-equivalent names. Existing artifacts remain accessible even if their status is missing or invalid; show a clear message when the requested artifact or status is missing or unreadable. Use the existing JSON schema and StrictYAML where suitable for YAML display, without adding PyYAML. Specle does not need to parse the displayed YAML back.

## Verification

Exercise each requested form, YAML status display and missing artifact behaviour without changing records, including active and archived specs with missing or invalid status.
