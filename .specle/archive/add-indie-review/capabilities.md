# Proposed capability changes: independent CLI-agent review

## Updated: distribution

Extend managed skill installation and update to provide designated user-owned skill resources. Initial installation supplies the review-agent configuration and prompt resources; ordinary, no-op and forced updates add missing resources without replacing existing user-edited copies. Preserve unrelated project content and existing managed-resource behavior.

## Updated: review

Add `indie-review` as an independent multi-client review entry point. Resolve the requested target and revisions, dispatch configured available agents independently through host process tools, collect their direct JSON source reviews, collate relevant same-target findings with reviewer references and prior decisions, and hand the result to user-led triage. Preserve existing local review, authoritative triage decisions and external review boundaries.

Findings records carry versions, local timestamps with timezone, target and client evidence, self-contained findings and references. Model or tuning metadata is included only when obtained from agent output. Failed or invalid reviews are reported distinctly from successful empty reviews.

## Updated: workflow-help

Document discovery and selection of user-configured review clients and instances, the supported review targets, editable skill-relative configuration and prompts, and the direct handoff from `indie-review` to triage. Users can configure additional clients without code changes.
