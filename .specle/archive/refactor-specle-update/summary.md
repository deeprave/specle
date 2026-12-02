# Summary: Version-based managed updates

## Summary

Specle now updates managed skills and policies using per-document release versions rather than a manifest or content fingerprints.

## Outcome

Managed documents with missing or older versions are updated without confirmation, while matching versions are left in place. Newer installed versions block the update unless force is explicitly used. Unmanaged collisions require confirmation.

## What changed

Skills and policies use the common `specle_managed` ownership marker and individual `specle_version` metadata. Update validates the projected installation before applying changes and regenerates the skill index after an approved update. Force dry runs show the managed additions, replacements and retirements they would perform. Validation reports version drift without claiming to detect local content edits.

## Key decisions and limits

The release workflow advances a blueprint document's version only when it changed since the previous release tag, or assigns all versions when there is no previous release. Templates and legacy marker migration are outside this change.
