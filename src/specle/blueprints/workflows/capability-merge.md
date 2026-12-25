---
name: capability-merge
description: Stage and reconcile capability changes as work reaches the default branch.
usage: Use after implemented capability changes, confirmed default-branch delivery, or cancellation.
specle_managed: true
specle_version: "1.0.0"
---

# Stage and reconcile capabilities

Use the `control-directory`, `operation-locks`, and `capability-snapshot` workflows. The caller names the change and chooses **stage**, **reconcile**, or **cancel**. Apply its reservation and delivery safeguards; this workflow does not select a change or establish that a delivery occurred.

## Capability documents

Content before a `## Pending changes` addendum is confirmed. A document without that addendum is entirely confirmed. Within an addendum, use one `### <change-name>` section per contributing change, with ordinary Markdown describing that change's implemented additions, modifications, removals, and known conflicts. Use the existing change name and identify the affected confirmed requirements or scenarios. Do not put a planning-only proposal into a pending section as though it had been implemented. Pending content is context for other work, not confirmed behaviour.

For a newly introduced capability, create its document with an identifying title and pending section, without asserting any undelivered behaviour as confirmed. Preserve confirmed text, unrelated pending sections, user-authored material, and other document content. If an existing heading or section cannot safely be identified as the managed addendum or as the named change's section, stop and ask the user rather than replacing it. If there are no remaining pending sections, remove only the empty addendum heading. Never infer ownership from text that does not identify the change.

## Procedure

1. For staging or reconciliation, inspect the change's available proposal and actual implemented work, the applicable delivery evidence, and affected capability documents, including existing sections owned by the change. When the change is not checked out, inspect its recorded delivery branch or request head read-only instead of assuming the invoking checkout contains its work; preserve existing sections if that evidence is unavailable. If implementation or ownership is unclear, report what cannot be established; do not invent an update. For cancellation, inspect the change and find existing sections owned by it, including sections no longer named by its proposal; do not require removed implementation work to remain available. Identify all affected capability files and changes before acquiring locks.
2. Acquire the capability lock and the full affected change lock set. Reread the change, reservation, capability documents and the proposal or implementation evidence required by the chosen operation. If the required lock set changes, release and reacquire the complete set before continuing. Keep recoverable preimages of affected files. Release locks before user interaction or external calls; afterwards reacquire and reread the same evidence before applying any decision.
3. For **stage**, add or refresh the named change's section in each affected document to describe the work actually implemented. If evidenced delivered work is already represented in confirmed content, do not stage those effects again; stage any implemented follow-up that has not reached the default branch. If evidence is insufficient to distinguish those cases, report the ambiguity. Keep one section per change per capability; remove that change's stale staged content when the implementation no longer contains it. Preserve confirmed content and every other change's section. Repeating the operation with unchanged evidence leaves the same content.
4. For **reconcile**, require evidence that the relevant work reached the configured default branch. A successful direct delivery to that branch qualifies; a local or remote branch must have merged into the default branch. A merge to an intermediate branch alone does not qualify. If no section remains and the delivered effects are already confirmed, the operation is complete without rewriting the document; otherwise report missing evidence rather than inventing a section. Compare the named section with the latest confirmed content and other pending sections. Discuss unresolved conflicts with the user before updating confirmed text. Apply only the delivered change's agreed effects, then remove its pending section; retain the other sections. If later follow-up implements additional work, stage it separately and do not treat it as delivered because an earlier delivery merged.
5. For **cancel**, remove the named change's pending sections only. A closed, unmerged PR is not cancellation: keep its sections while the change remains active. Preserve the confirmed content and other pending sections.
6. Use recoverable writes for all affected files. On failure or ambiguity, preserve the confirmed and pending information, retain preimages where recovery is needed, report the affected paths and stop. Do not report reconciliation or cancellation cleanup as complete until its updates succeed. Release locks promptly.
