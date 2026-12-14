# Requirements

## Requirement 1: Discover a newer installed CLI release

**User Story:** As a Specle user running an installed CLI, I want `specle update` to detect a newer PyPI release before comparing blueprints, so my deployment can receive the latest managed inventory.

### Acceptance Criteria

1. Before a non-dry-run deployment update, an installed `uv tool` Specle CLI SHALL obtain the installed Specle version from authoritative package metadata and query PyPI for the latest applicable published Specle version.
2. Version comparison SHALL use PEP 440 semantics and SHALL make prerelease eligibility explicit rather than relying on lexical ordering.
3. When the installed version is current, the command SHALL retain the existing deployment-update behaviour without invoking `uv tool update`.
4. When PyPI reports a newer applicable version, the command SHALL not compare or apply the target deployment using the stale in-memory blueprint inventory.
5. An unavailable, malformed, or otherwise unverifiable PyPI response SHALL report an actionable failure and SHALL not silently proceed as though the installed CLI were current.

## Requirement 2: Update the installed tool and resume safely

**User Story:** As a Specle user with an outdated installed CLI, I want the command to refresh itself and continue the requested deployment update, so I do not need to run separate commands or accidentally update from stale blueprints.

### Acceptance Criteria

1. When a newer applicable PyPI release is available, `specle update` SHALL invoke `uv tool update specle` for the installed tool before deployment planning or mutation.
2. After a successful tool update, the command SHALL restart the original update request through the refreshed CLI, preserving the target directory and supported options.
3. The resumed request SHALL use the refreshed package's blueprints and SHALL not repeat the self-update indefinitely.
4. A failed tool update or failed restart SHALL report which phase failed and SHALL not apply the target deployment update from the stale process.
5. The ordinary deployment update, including dry-run, conflict confirmation, force, validation, and recovery behaviour, SHALL run unchanged after a successful restart.

## Requirement 3: Preserve explicit invocation boundaries

**User Story:** As a developer or user of another installation method, I want self-update behaviour to be limited to the supported installed-tool path, so source and ephemeral invocations are not unexpectedly mutated.

### Acceptance Criteria

1. `specle update --dry-run` SHALL not query PyPI for the purpose of mutation, invoke `uv tool update`, restart the process, or modify the deployment.
2. A source checkout, `uvx` invocation, or installation method that is not an installed `uv tool` SHALL not run `uv tool update specle` implicitly.
3. For an invocation outside the supported self-update path, the command SHALL report the relevant current-package limitation or an actionable manual update route before using its local blueprints.
4. The self-update preflight SHALL preserve the existing explicit-target requirement and SHALL never infer a deployment target.

## Requirement 4: Maintain secure and testable external interactions

**User Story:** As a maintainer, I want the self-update preflight to use bounded external inputs and subprocesses, so release metadata and tool execution cannot silently change update decisions.

### Acceptance Criteria

1. PyPI metadata SHALL be parsed as untrusted external input and validated before version comparison.
2. The tool-update subprocess SHALL use an explicit executable and argument vector, capture failure details safely, and avoid shell interpolation.
3. Tests SHALL isolate PyPI responses, installed-tool detection, subprocess outcomes, and restart execution without requiring network access or mutating the developer's real tool installation.
4. Existing deployment update tests and behaviour SHALL remain valid when no self-update is required.
