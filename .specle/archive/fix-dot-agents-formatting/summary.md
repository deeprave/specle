# Summary: Agent document formatting

## Summary

Specle’s managed agent documents now use a stable Prettier-compatible representation without discovering or imposing host-project formatter configuration.

## Outcome

Fresh installs, updates and regenerated skill indexes preserve the managed document format, including the canonical onboarding example’s required blank line.

## What changed

The package blueprints and checked-in managed documents were reformatted with the selected preserved-prose baseline. Legacy canonical onboarding examples are normalised during bootstrap and update, while other shared guidance remains unchanged.

## Key decisions and limits

Formatting verification uses an external `npx` invocation rather than installing Node modules into the project. No formatting-specific automated tests were added. The formatter scope is limited to package-managed resources and generated index output.
