# Logging guidance

Specle requires no logging framework or persistent logs.

The management CLI should produce only minimal, concise console output needed to describe its operation or an actionable failure. Commands use standard output and standard error; status also supports Markdown output.

No separate log-level, PII/redaction or retention policy is established; there are no persistent logs.
