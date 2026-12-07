# Design: Add online install

## Overview

Add repository-root `install.sh` and `install.ps1` entrypoints for macOS/Linux and native Windows. Each accepts no target-directory argument, reuses a native `uv` found on `PATH`, or invokes Astral's official platform-native installer to install paired `uv` and `uvx` executables. The selected `uv` then runs `uv tool install specle`.

The installer wrappers own only argument validation, concise status output, uv availability and user-tool installation. They never initialize a project; after installation they direct the user to choose a target and run `specle init <target-directory>` explicitly.

Affected capability: **ADDED — Online installation**. It provides pipeable platform-native entrypoints that install Specle as a user tool and preserve explicit-target `specle init` as a separate user action. No current capability conflicts with this addition.

## Architecture

```text
curl or PowerShell remote invocation
            |
            v
  install.sh / install.ps1 (no target)
            |
            +-- reject unexpected arguments
            |
            +-- native uv on PATH? -- yes --> uv tool install specle
            |
            +-- no --> official Astral installer
                         |
                         v
                installed uv tool install specle
                         |
                         v
                print: specle init <target-directory>
```

`install.sh` uses Bash strict failure handling; `install.ps1` preserves native command failure status. Both use Astral's documented installer URL, leaving platform and architecture selection with Astral. They set Astral's `UV_NO_MODIFY_PATH` control only while bootstrapping, so the installer does not write shell startup files. After bootstrap, each resolves the installed `uv` executable directly for the current process without mutating the caller's `PATH` before running the tool installation.

## Shell-path guidance

After installing Specle, each wrapper queries `uv tool dir --bin`, checks its exit status, and compares that directory with individual `PATH` entries. If it is already present, the wrapper prints the ordinary `specle init <target-directory>` command. Otherwise it prints the fully qualified executable command and tells the user to configure PATH using their own shell policy. The wrappers never invoke `uv tool update-shell`, write profile files, or mutate the invoking shell's `PATH`.

## API / data

New repository files:

- `install.sh` supports streamed execution as `curl -fsSL <published-script-url> | bash`.
- `install.ps1` supports streamed execution through PowerShell's documented remote-script invocation form.

Both scripts accept no positional arguments, reject unexpected arguments with short usage output, print whether they use existing or newly installed `uv`, and delegate exactly `uv tool install specle`. They do not create project state or managed guidance.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Unexpected argument | Print usage and return a non-zero status before bootstrap or delegation. |
| Existing `uv` available | Report reuse, invoke `uv tool install specle`, and propagate its exit status. |
| `uv` unavailable | Invoke Astral's official installer and resolve its paired installed `uv` executable directly, without changing the invoking shell's `PATH`. |
| Astral installation fails or no usable `uv` is available afterward | Return the failure without attempting tool installation. |
| Delegated `uv tool install specle` or `uv tool dir --bin` fails | Preserve its output and non-zero status. |
| Successful tool installation with the tool bin on `PATH` | Print the explicit `specle init <target-directory>` next step. |
| Successful tool installation with the tool bin absent from `PATH` | Print a shell-appropriate fully qualified `specle` command and leave persistent PATH configuration to the user. |

## Report/output rendering

The installers use concise output, for example:

```text
Using existing uv.
```

or:

```text
Installing uv through Astral.
```

All detailed tool-installation output is emitted unchanged by `uv tool install specle`.

## Test strategy

Add behavioral tests that run each script with controlled command shims to verify no-argument validation, existing-`uv` delegation, official installer invocation, delegated failure propagation, both post-install PATH guidance outcomes, and PowerShell streamed-session PATH non-mutation. Exercise Bash directly on the current Linux runner and PowerShell natively on a Windows CI job or equivalent native PowerShell environment; do not test the installer by performing a live network installation. Keep the existing pytest, Ruff and ty gates, and validate the documented streamed invocation forms.
