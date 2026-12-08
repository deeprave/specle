# Make milestone updates follow durable transitions

## Problem

The optional `.specle/context.json` handover is maintained by agents, but its milestone instructions are separate from the operations that change durable state. Milestones are sometimes missing or repeated, leaving an incomplete and noisy handover even when status and archive records establish what happened.

The handover also needs to convey more than a history of milestones. A new agent can inspect specs to discover work, but still needs the practical context left by the previous agent: what is underway, what matters now, and the reasoning or unresolved points needed to continue effectively.

## Outcome

Tie milestone maintenance to durable state transitions and archive events, rather than assuming that invocation of a particular skill means an event occurred. When context maintenance is enabled, record first activation, creation of a new delivery from an approved change, and archival with its actual outcome. A committed item archived as complete records archive finalisation and the evidenced delivery state; final delivery may still be pending, for example while a pull request awaits merge. Archival from any other status, including cancellation, also records its actual outcome. An archive event produces one milestone even when it fits more than one description.

First activation is distinct from estimating an unselected normal change. For spikes as well as normal and abbreviated work, preserve the first-activation distinction on resumption.

The handover stays optional, ignored and worktree-local. Durable lifecycle and delivery records remain authoritative, and retries must not duplicate a milestone. Existing project settings and permissions for maintaining handover context still apply. Keep roughly 8–12 recent, relevant milestones, pruning older entries to prevent unbounded growth without imposing a strict limit.

Clarify the context policy so that agents maintain a concise, useful handoff as well as milestones. Current focus, relevant decisions and their rationale, unresolved questions or blockers, and useful next steps are examples of context that may help a successor; the contents should reflect what is actually useful rather than duplicating the specs or requiring empty sections.

## Scope and boundaries

Cover normal changes and applicable sidecars and spikes wherever they undergo these events. Preserve existing todos, directives and other handover data. Do not infer activation, delivery or completion merely from a skill being invoked. Determine an evidence-based identity for a new delivery and how to handle interrupted or repeated transitions during design; avoid inventing past events or treating a delivery update as a new delivery without evidence.

## Verification direction

Check first activation versus resume, new delivery versus retry or update, completed and other archive outcomes, duplicate prevention, and context settings. Confirm that the milestone accurately reflects the durable event, even when more than one skill can lead to it.
