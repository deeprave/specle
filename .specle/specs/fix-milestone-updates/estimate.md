# Estimate: Durable milestone and handoff updates

## T-shirt size

M

## Breakdown

Approximately 2–4 new files and 5–10 modified files, depending on the chosen transition integration; approximately 5–7 tasks. The work spans lifecycle event recording, retry behaviour, handoff guidance, compatibility and delivery models. The number of affected skill blueprints depends on where event handling is integrated.

## Confidence

Medium: the lifecycle is currently executed by agents following skills rather than a central transition service. The integration method affects reliability, scope and how retries are recovered.

## Recommendation

Produce a design before tasks. Resolve how to connect milestone maintenance to durable transitions and handle partial failures without making optional context block lifecycle work. Keep this independent of other pending changes.

## Similar past work

`resurrect-context-json` established optional worktree-local context; `restructure-spec-state` established durable per-spec lifecycle records.
