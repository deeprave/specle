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
    curl -LsSf https://astral.sh/uv/install.sh | UV_NO_MODIFY_PATH=1 sh
    uv_command="${UV_INSTALL_DIR:-$HOME/.local/bin}/uv"

    if [[ ! -x "$uv_command" ]]; then
        printf 'Astral installed uv, but no executable was found at %s.\n' "$uv_command" >&2
        exit 1
    fi
fi

"$uv_command" tool install specle
tool_bin="$("$uv_command" tool dir --bin)"
path_contains() {
    local path_entry
    local old_ifs="$IFS"

    IFS=:
    for path_entry in $PATH; do
        if [[ "$path_entry" == "$1" ]]; then
            IFS="$old_ifs"
            return 0
        fi
    done
    IFS="$old_ifs"
    return 1
}

if path_contains "$tool_bin"; then
    printf 'Next: specle init <target-directory>\n'
else
    printf 'Next: %q init <target-directory>\n' "$tool_bin/specle"
    printf 'Configure PATH using your own shell policy to run specle by name.\n'
fi
