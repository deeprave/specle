# Fix Dependabot auto-merge and Markdown lint

## Defects

The Dependabot auto-merge workflow runs `gh pr checks --required --watch --fail-fast` immediately. On PR #71, it exited with “no required checks reported” while the `Verify` job was waiting for its prerequisite jobs, so auto-merge was never enabled even though the branch ruleset requires `Verify`.

The document-validation markdownlint job on the same PR failed with `MD033/no-inline-html` for the README's `<p>` and `<img>` elements used to centre and size the Specle icon. The diagnostics are recorded in GitHub Actions job `146599616230`.

## Expected behaviour

Eligible Dependabot updates must not fail merely because checks have not yet appeared. Use GitHub's PR-level status rollup and merge state without selecting a commit or hard-coding check names. Wait for pending or expected CI and for a blocked PR, stop on failure or error, and merge only when the rollup succeeds and the PR is clean. A missing status or timeout must not be treated as success. Preserve the existing eligibility and merge policy.

Keep the workflow straightforward to reuse across repositories that share these rules and the auto-merge bot. Expose `DEFAULT_BRANCH` with default `main`, `CHECKS_DELAY` with default `30s`, and `CHECKS_TIMEOUT_MINUTES` with default `15` near the top of the workflow, so those values are easy to find and adapt. Ensure branch triggering and runtime checks remain consistent with the configured branch; account for GitHub Actions trigger syntax when designing the configuration.

Document validation must accept the intended centred, constrained README icon without broadly weakening unrelated Markdown checks. Preserve the icon and its externally accessible URL.

## Reproduction and evidence

1. Trigger the Dependabot workflow before `Verify` is reported and observe the required-check command exit rather than wait.
2. Run the configured document-validation markdownlint against the README and observe `MD033` on its `p` and `img` elements.

## Likely cause and approach

The check watcher assumes a required check is already present, while `Verify` is dependent on earlier jobs. Wait for GitHub's PR-level rollup and merge state with a bounded workflow timeout. Resolve the Markdown rule conflict as narrowly as practical, consistent with the existing icon presentation and document tooling.

## Verification

Inspect the workflow and use existing project and documentation checks without creating workflow or workflow-helper tests. Verify the README passes the configured markdownlint while retaining its centred icon. Do not create formatting-only tests or install Node modules into the project. GitHub describes the PR status rollup as information for its head ref; the merge state is GitHub's separate PR-level merge assessment.
