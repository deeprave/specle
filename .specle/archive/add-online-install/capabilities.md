# Capability proposal: Add online install

## Added

### Online installation

Provide platform-native, pipeable entrypoints that install Specle as a reusable user tool without requiring pre-existing uv.

#### Requirement: Provide platform-native online installers

The repository provides `install.sh` for macOS/Linux Bash and `install.ps1` for native Windows PowerShell. Each supports documented streamed no-argument invocation, installs the published Specle package through `uv tool install specle`, and leaves project initialization explicit.

##### Scenario: Install Specle from Bash

- **WHEN** a user streams `install.sh` to Bash without a target directory
- **THEN** the script installs Specle as a user tool and directs the user to run `specle init <target-directory>` explicitly

##### Scenario: Install Specle from PowerShell

- **WHEN** a user invokes streamed `install.ps1` without a target directory
- **THEN** the script installs Specle as a user tool and directs the user to run `specle init <target-directory>` explicitly

#### Requirement: Reuse or install paired uv tools

Each installer reuses a usable native `uv` on `PATH`. When unavailable, it invokes Astral’s official platform-native installer to install paired `uv` and `uvx` tools, then uses `uv` to install Specle. The installers do not maintain a platform archive map.

##### Scenario: Reuse installed uv

- **WHEN** a usable native `uv` is available on `PATH`
- **THEN** the installer reports the reuse, installs Specle through `uv tool install specle`, and propagates the delegated command’s exit status

##### Scenario: Install uv before Specle

- **WHEN** no usable native `uv` is available
- **THEN** the installer uses Astral’s official installer, uses its paired `uv` to install Specle, and reports the explicit initialization next step

#### Requirement: Preserve Specle installation ownership

The installers keep console output concise and preserve delegated `uv tool install` output and actionable failures. They do not copy managed skills, generate indexes or duplicate Specle initialization preflight, replacement or policy behavior.

##### Scenario: Preserve explicit initialization

- **WHEN** `uv tool install specle` succeeds
- **THEN** the installer displays `specle init <target-directory>` guidance without initializing any project

#### Requirement: Preserve user-owned shell PATH policy

The installers do not modify shell startup files, invoke `uv tool update-shell`, or mutate the invoking shell's `PATH`. After installation, they query uv's tool-bin and print the ordinary Specle command only when that bin is already on `PATH`; otherwise they print a fully qualified command and leave persistent PATH configuration to the user.

##### Scenario: Bootstrap without PATH mutation

- **WHEN** a streamed installer bootstraps uv
- **THEN** it resolves the installed uv executable directly without changing the invoking shell session's `PATH`

##### Scenario: Tool bin is absent from PATH

- **WHEN** Specle installs successfully and uv's tool-bin is not on `PATH`
- **THEN** the installer prints a fully qualified command for explicit initialization and leaves PATH configuration to the user

Sources: `add-online-install` requirements, design and tasks.
