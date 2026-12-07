# Summary: Dependabot auto-merge and Markdown lint

## Summary

Dependabot updates wait for pull request readiness before auto-merge, and the centred Specle icon passes Markdown lint.

## Outcome

Eligible updates no longer fail simply because checks have not yet appeared. A failed CI status stops the merge, while a blocked pull request has time to become ready.

## What changed

The workflow polls pull request status with configurable branch, delay and timeout settings. The README uses a narrowly scoped Markdown lint exception around the icon.

## Key decisions and limits

The default status wait is limited to 15 minutes. The workflow is intended for repositories with similar merge rules and does not retry after a later approval.
