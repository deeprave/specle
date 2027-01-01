# Logging guidance

The management CLI produces minimal, concise console output needed to describe its operation or an actionable failure. Commands use standard output and standard error; status also supports Markdown output.

Normal logging verbosity is configured with `--log-level`; `trace` includes diagnostic lock timing and all higher logging levels. Logging goes to standard error by default. The optional global `--log-file` directs normal logging to the specified file and allows detached lock holders to record their expiry after their initiating command exits. No log file is created by default.

Avoid unnecessary sensitive data in diagnostic events. No separate retention policy is established.
