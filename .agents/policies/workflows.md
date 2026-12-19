---
specle_version: "1.1.0"
specle_managed: true
---

# Managed workflows

A workflow is a reusable Specle procedure. Skills remain user-facing entry points and name a workflow when its procedure is needed. Policies define rules and invariants; workflows describe steps and stop conditions. Preserve each calling skill's context and task-specific decisions.

When a managed skill or workflow says `Use the <name> workflow`, where the workflow name is formatted as inline code, resolve `<name>.md` relative to this policy at `../workflows/`. Read the resolved document before performing its procedure. Resolve from the location of this policy, not the current working directory or an assumed project `.agents` directory, so project and global installations use their own workflows.

Workflow documents use concise descriptive names. Their `name` front matter matches the filename stem; `description` states their purpose and `usage` states when to use them. Managed workflows also have `specle_managed` and `specle_version` metadata. They are managed guidance resources, not discoverable skills. If a required workflow cannot be found or read, report its name and expected location and stop the affected procedure.
