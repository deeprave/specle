# Estimate: Add trusted publishing

- **T-shirt size:** M
- **Breakdown:** 1 new workflow file, 1 deleted Git-backed test module, 1 modified test module, 2 implementation tasks, and release-safety risks around dispatch identity, OIDC permissions, already-published versions, release creation after publication, and test-induced repository mutation.
- **Confidence:** High
- **Recommendation:** Keep the trusted-publishing and repository-safety bugfix together because the release workflow's required test gate depends on a safe test suite. The exact ghbot release workflow and its archived review-fix record establish the required workflow structure; adapt only Specle-specific names and immutable action pins. Do not add or run workflow-specific tests or Git subprocess tests.
- **Similar past work:** ghbot's `python-release-publish.yml` and archived `release-workflow-review-fixes` change address the same checkout-permission, unreleased-version, and fresh-job repository-selection failures.
