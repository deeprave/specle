# Summary: Online installation

## Summary

Specle can be installed as a persistent uv tool using platform-native online installers for macOS, Linux and Windows.

## Outcome

The installers reuse uv when available or install it through Astral, then guide the user to initialise a chosen project explicitly.

## Key decisions and limits

The installers leave shell startup files and the invoking shell's PATH under the user's control. When uv's tool directory is absent from PATH, they show a fully qualified command.
