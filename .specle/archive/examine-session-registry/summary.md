# Summary: Shared Specle control and guidance

## Summary

Projects can share Specle change records and managed guidance while retaining project ownership and stable session identities. Existing local projects can migrate their active and archived changes into shared control using a preflighted, resumable conversion.

## Outcome

Shared initialisation and migration preserve project-owned content, transfer records with their project attribution, and establish the shared binding only after required migration succeeds.

## What changed

Migration checks for collisions, paused work and other detectable conflicts before moving records. It preserves recoverable progress, permissions and directory modification times where supported. Active and archived changes can be renamed with safeguards for selected or paused work. Shared managed guidance supports optional native discovery links, including Windows junctions.

## Key decisions and limits

Migration requires exclusive use of the local Specle directory and no selected or paused changes. Shared rename checks the current repository and registered sessions; complete discovery of other participating projects is deferred to multi-project support.
