# Requirements: add online install

## Introduction

Specle can be run through `uvx`, but an online installer should establish Specle as a reusable user tool rather than initialize an unknown target directory. Provide small platform-native entrypoints that install the published package through `uv tool install specle` and explain the explicit follow-up initialization command.

## Glossary

- **Online installer:** a repository-distributed `install.sh` or `install.ps1` script executed through its platform-native shell from a remote stream or local checkout.
- **User tool:** the persistent Specle command installed by `uv tool install specle` in uv's user tool environment.
- **Paired uv installation:** Astral's standard installation of both `uv` and `uvx` through its official platform-native installer.

## Requirements

### Requirement 1: Provide platform-native pipeable installers

**User Story:** As a developer without a local Specle checkout, I want to pipe the appropriate platform-native script to my shell so I can install Specle as a reusable command.

#### Acceptance Criteria

1. The repository SHALL provide an executable `install.sh` Bash script for macOS and Linux.
2. The repository SHALL provide an `install.ps1` PowerShell script for native Windows.
3. The Bash script SHALL support standard-input execution through `curl -fsSL <published-script-url> | bash`.
4. The PowerShell script SHALL support standard-input execution through PowerShell's documented remote-script invocation form.
5. Each script SHALL accept no positional target-directory argument and SHALL fail with concise usage guidance when unexpected arguments are supplied.
6. Neither script SHALL infer a project directory or invoke `specle init`.
7. Each script SHALL install the published Specle package with `uv tool install specle`.

### Requirement 2: Use an existing uv when available

**User Story:** As a developer with uv already installed, I want the installer to reuse my `uv` command rather than download another copy.

#### Acceptance Criteria

1. IF a usable native `uv` command is available on `PATH`, THEN the applicable script SHALL use it to run `uv tool install specle`.
2. Each script SHALL report the command it is using without verbose logging.
3. Each script SHALL propagate the delegated command's non-zero exit status.

### Requirement 3: Install paired uv tools only when necessary

**User Story:** As a developer without uv, I want the platform-native installer to install uv through Astral so Specle can become a reusable user tool.

#### Acceptance Criteria

1. IF `uv` is unavailable, THEN the applicable script SHALL invoke Astral's official installer using its standard persistent installation path.
2. The Bash script SHALL use Astral's supported macOS/Linux installer path; the PowerShell script SHALL use Astral's supported Windows installer path.
3. Each script SHALL use the installed `uv` executable to run `uv tool install specle`.
4. Platform and architecture selection SHALL remain the responsibility of Astral's official installer rather than a Specle-maintained archive mapping.

### Requirement 4: Keep project initialization explicit

**User Story:** As a developer installing Specle, I want clear next-step guidance so I choose the project directory before managed guidance is initialized.

#### Acceptance Criteria

1. After successful installation, each script SHALL display a concise `specle init <target-directory>` next step.
2. The script SHALL not copy skills, construct an index, or duplicate CLI initialization preflight, replacement, or policy logic.
3. The script SHALL preserve `uv tool install` output and actionable failures for the user.

### Requirement 5: Preserve user-owned PATH configuration

After installation, each script SHALL inspect uv's tool-bin directory. If it is on PATH, it SHALL print `specle init <target-directory>`; otherwise it SHALL print a fully qualified executable command and leave persistent PATH configuration to the user. Neither script SHALL modify shell startup files or invoke `uv tool update-shell`.

#### Acceptance Criteria

1. Neither script SHALL modify the invoking shell process's `PATH`, including while resolving a newly bootstrapped uv executable.
2. IF uv's tool-bin is already on `PATH`, THEN the applicable script SHALL print the ordinary `specle init <target-directory>` command.
3. IF uv's tool-bin is absent from `PATH`, THEN the applicable script SHALL print a shell-appropriate fully qualified Specle executable command and leave persistent PATH configuration to the user.

## Non-Functional Requirements

- `install.sh` is Bash, not a portable-POSIX-shell compatibility layer; `install.ps1` is PowerShell for native Windows.
- Each installer must be safe for non-interactive use and must not prompt for input.
- It must use concise console output and no persistent logging.
- The implementation must use documented official Astral installer endpoints rather than an unverified third party or a Specle-maintained archive matrix.
- This change is independent of the queued CLI update and manifest changes. It must not rely on either feature.
