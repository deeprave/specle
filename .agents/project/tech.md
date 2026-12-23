# Technology guidance

Specle is a Python project requiring Python 3.13 or later. Python scripts are asynchronous and use AnyIO with the default `asyncio` runtime.

Use `uv` for Python environment and package management. Specle may be published to PyPI or distributed directly from GitHub.

The project uses a `src/` layout. The `specle` command is a small `argparse`-based management CLI for distribution management and spec reporting.

When a CLI command and a skill expose the same operation, give them the same name.

Use UK/AU spelling except for established software-industry exceptions such as `license`, `artifact`, and `color`. Do not hard-wrap Markdown prose paragraphs.

The package uses AnyIO, filelock, jsonschema, packaging, python-dateutil and strictyaml as runtime dependencies, and `uv_build` as its build backend. No application framework beyond the documented Python libraries is established.

Architectural decisions require the user’s direction; do not make them unilaterally.

Avoid refactorings that invalidate paused work preserved in Git stashes or other saved refs. Consider the effects on every change and sidecar that may be represented in that work.
