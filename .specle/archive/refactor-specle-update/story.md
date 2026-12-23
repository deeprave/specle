# Refactor Specle update

Replace Specle's manifest- and fingerprint-based update decisions with per-blueprint `specle_version` metadata. Initialise versioned blueprint documents from the project version declared in `pyproject.toml`, and change an individual document's version only when that document changes.

An installed managed skill with the same version as its blueprint needs no update. When the installed version is missing or older than the blueprint version, replace the managed skill without confirmation or detecting local drift. Remove retired managed skills without confirmation. An unmanaged skill collision requires confirmation. Preserve the existing treatment of unmanaged skills and collisions, and retain the existing installation and update workflow except where this change explicitly revises it.

Remove manifest-consuming update code and skill fingerprinting and hashing support. This does not implement templates, stored template variables, generated-output baselines or drift detection; those remain future work. Version representation for future supporting resources without frontmatter remains outside this change. No API or schema version bump is authorised by this definition.

The separate `change-manifest-scope` work removes the maintained blueprint manifest file and its CLI command. This change removes the remaining update-side manifest and fingerprinting code.

Audit and update the local release skill, managed inventory and frontmatter parsing, validation, update-plan reporting, generated indexes, documentation and affected behaviour tests. Preserve unmanaged collision handling and the meaningful dry-run and force/confirmation workflow. The release process must update versions only for blueprint documents that changed and must not unilaterally bump project, API or schema versions. Replace checksum-based content drift reporting with version-based verification: compare every managed blueprint version against the installed project inventory, report version differences and missing `specle_version` values as drift, and identify what needs update. The `verify` skill uses the same verification path. Matching version metadata alone cannot prove that content is unmodified. Generic repository manifests and review-source fingerprints are unrelated and remain in place.

Each versioned blueprint document owns its own version. At release, after the user-authorised project version update, compare documents against the previous release tag: update the version of changed documents, retain the version of unchanged documents, and assign the current version to every document when no previous release exists. Managed policies follow the same update, retirement and unmanaged-collision rules as managed skills. Representation of future supporting files without frontmatter remains a later design detail.

A newer installed managed document is a preflight conflict that blocks the whole update unless `--force` explicitly authorises replacing it with the older blueprint; `--yes` alone does not authorise the downgrade. A malformed managed policy version is treated as missing.

Packaged managed skill and policy blueprints must have valid, present versions; blueprint validation and update preflight reject missing or invalid versions before applying updates. Installed policies with missing or malformed versions remain unversioned.

Policy version parsing requires balanced, matching quotes. Malformed packaged values fail preflight; malformed installed policy values are treated as unversioned.

Use `specle_managed: true` as the common ownership marker for managed skills and policies. Retain `specle_group` as skill grouping metadata.

Update does not reject a stale generated skill index; it validates the actual skills and lifecycle, then regenerates the index after an approved update. Dry runs and declined conflicts do not write the index. `specle validate` can still report a stale index.

Update validates dependencies and lifecycle on the complete projected post-update inventory after planning all additions, replacements, removals and retained skills, before any writes.

Force preflight validates the inventory that the force operation will actually install; ordinary update validates its selective projected inventory.

A force dry run reports the managed replacements and retirements the force operation would perform, including matching-version documents, without modifying files.
