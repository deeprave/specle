---
name: spec-names
description: Apply spec naming and collection discovery rules.
usage: Use when naming, locating, or enumerating specs in active or archived collections.
specle_managed: true
specle_version: "1.0.0"
---

# Spec names and discovery

A spec name MUST begin and end with a letter or digit, be lowercase and Unicode NFC-normalised, and consist of non-empty components of Unicode alphanumeric characters or Unicode combining marks separated by single ASCII hyphens (`-`). Leading, trailing, and repeated hyphens are invalid. The entire name MUST NOT be `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, or `LPT1`–`LPT9`, case-insensitively.

When enumerating active or archived collections, skip entries whose names begin with a period. They are not specs. Preserve diagnostics for other invalid names when the calling workflow requires them.

Before creating a spec, check for duplicate identities across both collections using Unicode NFC normalisation and case folding. Before mutating an existing spec, check for ambiguity in both collections and direct the user to `specle reconcile diagnose <name>` if necessary.
