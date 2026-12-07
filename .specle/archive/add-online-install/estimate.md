# Estimate: Add online install

## T-shirt size

M

## Breakdown

Add two platform-native installer entrypoints, update installation documentation, and establish focused verification for no-argument invocation, existing-`uv` delegation, official Astral installation, `uv tool install specle` exit propagation and post-install guidance. The scripts are small, but cross-platform execution and the persistent user-tool contract require careful design. Expected work: two new scripts, one documentation update, focused tests or harness changes, and CI or local verification adjustments as needed.

## Confidence

Medium. The repository already documents `uvx specle init` but has no installer scripts or shell-script test harness. The available Bash and PowerShell validation mechanisms, and reliable same-process use of a newly installed uv executable, need confirmation during implementation.

## Recommendation

Design before task planning. Keep the scripts thin wrappers around `uv tool install specle`, use Astral's official platform-native installer only when `uv` is absent, and leave project initialization as explicit post-install guidance. No dependency on queued work is needed.

## Similar past work

The archived `add-release-skill` change is release-process related but does not provide an online installer implementation. Existing `specle init` behavior in `README.md` remains the deliberate follow-up contract.
