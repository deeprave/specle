# Fix Specle self-update before deployment update

`specle update <target>` currently compares a deployment against the blueprints packaged with the CLI that is already running. An installed `specle` command therefore reports the deployment current when its own installed package is older than the latest Specle release; it never discovers the newer package inventory.

Before updating a deployment, an installed `uv tool` Specle CLI must determine whether its installed package version is current on PyPI. When PyPI has a newer applicable release, the command must run `uv tool update specle`, restart the update flow with the same target and options under the refreshed CLI, then perform the normal deployment update from the refreshed blueprints.

This is a self-update preflight for `specle update`, not a change to deployment inventory planning, conflict handling, or the update semantics of a current package. It applies only when the command can establish that it is the installed `uv tool` application; source checkouts, `uvx`, other installers, dry runs, unavailable PyPI metadata, and failed tool updates must remain explicit and safe rather than silently continuing with stale blueprints.

## Verification direction

Test current and outdated installed-tool cases, PyPI version comparison, prerelease eligibility, dry-run non-mutation, source and non-`uv tool` invocation boundaries, failed and unavailable external checks, preservation of target/options across restart, loop prevention, and the subsequent ordinary deployment update using refreshed blueprints. Retain the existing update-plan and conflict tests.
