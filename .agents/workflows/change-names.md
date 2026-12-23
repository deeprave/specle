---
name: change-names
description: Apply change naming and collection discovery rules.
usage: Use when naming, locating, or enumerating changes in active or archived collections.
specle_managed: true
specle_version: "1.0.0"
---

# Change names and discovery

A change name MUST begin and end with a letter or digit, be lowercase and Unicode NFC-normalised, and consist of non-empty components of Unicode alphanumeric characters or Unicode combining marks separated by single ASCII hyphens (`-`). Leading, trailing, and repeated hyphens are invalid. The entire name MUST NOT be `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, or `LPT1`–`LPT9`, case-insensitively.

When enumerating active or archived collections, skip entries whose names begin with a period. They are not changes. Preserve diagnostics for other invalid names when the calling workflow requires them.

Before creating a change, check for duplicate identities across both collections using Unicode NFC normalisation and case folding. Before mutating an existing change, check for ambiguity in both collections and direct the user to `specle reconcile diagnose <name>` if necessary.
