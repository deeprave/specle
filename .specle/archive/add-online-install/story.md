# Add online install

## Problem

New users must arrange uv themselves before they can install Specle as a reusable command-line tool. The existing explicit-target `specle init` command must remain a deliberate follow-up because an online installer cannot know which project should receive managed guidance.

## Goal

Provide `install.sh` for macOS/Linux and `install.ps1` for native Windows. Each may be streamed to its native shell, reuses `uv` when available, otherwise installs the paired `uv` and `uvx` tools through Astral's official platform-native installer, then runs `uv tool install specle`.

## Direction

The scripts install only Specle as a user tool. They must not accept or infer an initialization target, invoke `specle init`, or duplicate managed-installation behavior. After installation they give concise guidance to run `specle init <target-directory>` explicitly. Astral's official installers retain responsibility for operating-system and architecture archive selection, including platform-native signed executables.

## Verification

Test no-argument validation, existing-`uv` delegation, platform-native Astral installation invocation, `uv tool install specle` and `uv tool dir --bin` exit-status propagation, and post-install guidance. Confirm neither script initializes a target, constructs managed output, or mutates the invoking shell's `PATH`.
