# Fix PyPI metadata for 1.0.1

The published 1.0.0 release has no long project description because its package metadata does not declare a README. The distribution also omits the licence file and project links, and relative README links do not work on PyPI.

Include README.md and LICENSE in the distribution metadata, provide repository, documentation, issue and changelog links, use absolute README documentation links, bump the package and lockfile to 1.0.1, and rename the skills changelog to CHANGELOG-SKILLS.md.

This record was reconstructed after implementation and PR creation at the user’s request. No earlier lifecycle events are implied. The user prohibited new release-work tests.
