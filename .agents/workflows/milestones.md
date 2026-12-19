---
name: milestones
description: Reconcile a lifecycle milestone with optional context.
usage: Use when a skill records a lifecycle milestone governed by context policy.
specle_managed: true
specle_version: "1.1.0"
---

# Milestones

1. Before the caller's durable lifecycle transition, consult the context policy and determine whether context maintenance applies. Use the caller's event, identity and authoritative evidence; do not invent history.
2. Complete the durable transition before recording its milestone. Under the appropriate short locks, reread the context and evidence, then add or reconcile the event without duplicating an existing milestone.
3. If context is unavailable or disabled, follow the context policy and caller's failure handling. Preserve existing history and never treat context as the authoritative lifecycle record.
