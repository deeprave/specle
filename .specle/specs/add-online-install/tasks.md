# Tasks: Add online install

- [x] 1. Add behavioural coverage for the Bash installer’s no-argument validation, existing-`uv` delegation, official installer invocation, delegated exit status and next-step guidance. Files: `tests/test_online_install.py`, test helpers as needed.
  - [x] 1.1 Use controlled command shims; do not perform a live download.
  - [x] 1.2 Exercise standard-input Bash invocation as well as direct execution.

- [x] 2. Implement the Bash online installer. Files: `install.sh`.
  - [x] 2.1 Reject target-directory arguments, run `uv tool install specle`, and print explicit `specle init <target-directory>` guidance after success.
  - [x] 2.2 Reuse `uv` on `PATH`, otherwise use the official Astral installer and resolve its paired installed `uv` executable.

- [x] 3. Add native Windows behavioural test execution for the PowerShell installer. Files: `tests/test_online_install.py`, `.github/workflows/test.yml`, test helpers as needed.
  - [x] 3.1 Cover no-argument validation, existing-`uv` delegation, official installer invocation, exit propagation and next-step guidance with command shims.
  - [x] 3.2 Run the PowerShell behavior on a native Windows CI environment without performing a live download.

- [x] 4. Implement the PowerShell online installer. Files: `install.ps1`.
  - [x] 4.1 Reject target-directory arguments, run `uv tool install specle`, print explicit `specle init <target-directory>` guidance, and preserve the delegated command exit status.
  - [x] 4.2 Reuse `uv` when present, otherwise use Astral’s official installer and resolve its paired installed `uv` executable.

- [x] 5. Document supported streamed installer commands and their limits. Files: `README.md`.
  - [x] 5.1 Show no-argument Bash and PowerShell installer commands plus the explicit post-install `specle init <target-directory>` command.
  - [x] 5.2 State that the wrappers install Specle as a user tool, do not initialize a project, and do not replace `specle init` behavior.

- [x] 6. Preserve user-owned shell PATH configuration in post-install guidance. Files: `install.sh`, `install.ps1`, `README.md`, `tests/test_online_install.py`.
  - [x] 6.1 Determine whether uv's tool-bin is already on PATH without modifying profiles or invoking `uv tool update-shell`.
  - [x] 6.2 Print the ordinary command when present and a fully qualified executable otherwise; cover both outcomes on each platform.
  - [x] 6.3 Resolve bootstrapped PowerShell uv without mutating the invoking session's `PATH`; propagate tool-bin lookup failure and cover streamed execution.
