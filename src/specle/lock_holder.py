"""Internal process entry point for short-lived operation locks."""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

import anyio

from specle.change_locks import ChangeLockError, hold_locks, parse_duration
from specle.paths import ControlDirectoryError


def run() -> None:
    """Parse the internal holder arguments and retain the acquired locks."""
    if log_file := os.environ.get("SPECLE_CHILD_TRACE_FILE"):
        logging.addLevelName(5, "TRACE")
        logging.basicConfig(
            filename=log_file,
            level=5,
            format="%(levelname)s %(name)s %(message)s",
        )
    parser = argparse.ArgumentParser(description="Hold Specle operation locks.")
    parser.add_argument("--skip-ignores", action="store_true")
    parser.add_argument("timeout", type=parse_duration, help="Lock timeout in seconds.")
    parser.add_argument("collections", help="Comma-separated exclusive collections.")
    parser.add_argument("names", nargs="*", help="Change names to lock.")
    args = parser.parse_args()
    try:
        anyio.run(
            hold_locks,
            Path.cwd(),
            args.names,
            args.timeout,
            args.collections.split(",") if args.collections else [],
            args.skip_ignores,
        )
    except (ControlDirectoryError, ChangeLockError, OSError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    run()
