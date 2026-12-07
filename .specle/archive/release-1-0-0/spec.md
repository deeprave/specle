# Release Specle 1.0.0

## Problem

Specle is currently versioned as `1.0.0b1`. Its first stable release needs accurate package metadata and concise user-facing release documentation that reflects the current product and its managed skills.

## Outcome

Prepare version `1.0.0`, document its user-facing features and complete skill inventory, make online installation prominent and concise, and establish `1.0.0` as the first-release version for all versioned managed blueprint documents.

## Scope and boundaries

Update package metadata and any generated lockfile affected by the version change. Produce a product changelog and a separate skills changelog listing every shipped managed skill with a short, accurate description. Update the README to foreground online installation without long-winded instructions; present direct `uv tool install` as another installation method and `uvx` separately for individual commands. Audit and update the documentation, including the packaged `specle` skill, to reflect the shipped product and consistent installation guidance. Give the package description the care expected of a skill description: accurate, terse, complete and meaningful. Set every versioned managed skill and policy blueprint to `1.0.0` as a one-time first-release exception; future releases retain the existing rule that document versions change when the document changes between releases.

This definition prepares release work; it does not itself publish a package, create a tag, or change the release workflow. Release delivery and publication remain subject to the applicable workflow and explicit authorisation.

## Verification direction

Compare documentation and the skills changelog with the current packaged inventory and CLI, verify package and lockfile versions agree, check every applicable managed blueprint version, and run the established project quality and blueprint validation gates. Exclude the agreed macOS metadata baseline from both distribution formats, state the PATH prerequisite without prescribing shell setup, and keep installation instructions out of the installed `specle` skill. Do not create new tests for any of this release work.
