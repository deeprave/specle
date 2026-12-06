#!/usr/bin/env bash

set -euo pipefail

if (( $# != 0 )); then
    printf 'Usage: install.sh\n' >&2
    exit 2
fi

uv_command="$(command -v uv || true)"
if [[ -n "$uv_command" ]]; then
    printf 'Using existing uv.\n'
else
    printf 'Installing uv through Astral.\n'
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv_command="${UV_INSTALL_DIR:-$HOME/.local/bin}/uv"

    if [[ ! -x "$uv_command" ]]; then
        printf 'Astral installed uv, but no executable was found at %s.\n' "$uv_command" >&2
        exit 1
    fi
fi

"$uv_command" tool install specle
printf 'Next: specle init <target-directory>\n'
