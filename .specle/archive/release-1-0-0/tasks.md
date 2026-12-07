# Tasks: Release Specle 1.0.0

- [x] 1. Update package version, concise meaningful description and release-facing classifiers; regenerate `uv.lock`. Files: `pyproject.toml`, `uv.lock`.
- [x] 2. Audit and update release documentation, prominently presenting online installation with concise secondary `uvx` and `uv tool install` options. Files: `README.md`, `docs/`, packaged and installed `specle` skill where applicable.
- [x] 3. Write the 1.0.0 product changelog from shipped user-facing capabilities. Files: product changelog.
- [x] 4. Write the 1.0.0 skills changelog with one accurate brief description per packaged managed skill. Files: skills changelog.
- [x] 5. Set all versioned managed skill and policy blueprints to `1.0.0` under the first-release exception; preserve future versioning policy. Files: `src/specle/blueprints/skills/`, `src/specle/blueprints/policies/`.
- [x] 6. Verify metadata, distribution, documentation, full inventories and existing project gates without creating tests. Files: release artifacts and project tooling.
- [x] 7. Exclude the agreed macOS metadata baseline from distributions, correct concise PATH guidance, and remove the installation reference from both `specle` skill copies. Rebuild and inspect both artifacts and rerun relevant checks without creating tests. Files: `pyproject.toml`, `README.md`, `src/specle/blueprints/skills/specle/SKILL.md`, `.agents/skills/specle/SKILL.md`.
- [x] 8. Distinguish persistent installation via the online script or `uv tool install` from individual `uvx` command execution; keep guidance concise. Files: `README.md`.
- [x] 9. Replace the README status section with a concise CLI overview and document every CLI command and option in `SPECLE-CLI.md`, prioritising status, specs and spec, followed by troubleshooting, schemas, init and update. Files: `README.md`, `SPECLE-CLI.md`.
