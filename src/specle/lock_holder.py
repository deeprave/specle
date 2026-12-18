"""Internal process entry point for short-lived operation locks."""

from __future__ import annotations

import argparse
from pathlib import Path

import anyio

from specle.paths import ControlDirectoryError
from specle.spec_locks import SpecLockError, hold_locks, parse_duration


def run() -> None:
    """Parse the internal holder arguments and retain the acquired locks."""
    parser = argparse.ArgumentParser(description="Hold Specle operation locks.")
    parser.add_argument("timeout", type=parse_duration, help="Lock timeout in seconds.")
    parser.add_argument("collections", help="Comma-separated exclusive collections.")
    parser.add_argument("names", nargs="*", help="Spec names to lock.")
    args = parser.parse_args()
    try:
        anyio.run(
            hold_locks,
            Path.cwd(),
            args.names,
            args.timeout,
            args.collections.split(",") if args.collections else [],
        )
    except (ControlDirectoryError, SpecLockError, OSError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    run()
