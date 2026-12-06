# Estimate: Add trusted publishing

## T-shirt size

M

## Breakdown

- New files: ~1 GitHub Actions workflow, plus targeted workflow-structure validation if the repository's existing checks do not cover the release contract.
- Modified files: ~0–1, limited to the release workflow and any proportionate validation coverage.
- Estimated tasks: ~4: validate the dispatched `main` SHA and matching successful `Test` run; derive and reject existing release identities; build and publish through OIDC; create the release only after successful publication.
- Key risks: accurately querying GitHub Actions for a successful `Test` run on the exact dispatched SHA; keeping the workflow's permissions least-privilege while allowing release creation and OIDC publication; and ensuring neither a PyPI token nor a GitHub Actions environment is introduced.

## Confidence

High. The requirements specify the workflow path, trigger, ordering, version source and publication command, and the existing workflows establish the pinned checkout and setup-uv revisions to reuse.

## Recommendation

Design the cross-job validation and permissions explicitly before implementation. This is medium-sized because it introduces a security-sensitive release boundary and an exact-SHA CI gate, despite having a small file footprint. Keep the work independent of PR #86 and of external PyPI trusted-publisher registration; the repository change should only provide the `publish.yml` configuration.

## Similar past work

- `cleanup-complete` retained full `main` CI because later publishing depends on an exact merge-commit result, and extracted its GitHub Actions run lookup into `.github/actions/pr-validation-lane/action.yml`.
- The current `Test` workflow supplies the stable workflow name and pinned `actions/checkout` and `astral-sh/setup-uv` revisions that this workflow should follow.
