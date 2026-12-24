# Independent CLI-agent reviews

`indie-review` coordinates external CLI agents to review the same target independently, then collates their findings for user-led `triage`. It uses the executing agent's available process tools; it does not require a separate orchestration script.

Ask for `$indie-review list` to see configured clients and availability. A client name selects all its enabled, available instances, while a qualified name such as `matilda-light` selects one. For example, request a review of uncommitted changes against `HEAD` using Junie, Claude and Matilda. Other supported targets are the worktree or committed branch against the configured upstream/default branch, and a PR against its actual merge target.

Each running reviewer has an exclusive coordination directory under the shared control directory's `reviews/` directory. This prevents overlapping runs of the same configured reviewer across sessions that share that control directory. If an interrupted session leaves the directory behind, confirm the reviewer has stopped before removing it.

## Configuration and prompts

The installed skill contains `agents/review-agents.yaml` and `resources/reviewer-prompt.md`. They are user-owned: edit them for the installed clients and review expectations. `specle init` supplies the initial files, and `specle update` restores missing ones without replacing existing user edits, including during a forced update.

Each YAML client names a command and an argument list. A client can also define named instances in `agents`; each instance supplies its own arguments. Client arguments precede instance arguments. The skill passes configured values as separate arguments and does not infer model, effort or context settings from their contents.

```yaml
clients:
  - name: example
    description: Example review client
    command: example-agent
    agents:
      - name: light
        args:
          - "--model"
          - "replace-with-a-supported-model"
          - "{prompt}"
```

The example is a configuration shape, not a claim that `example-agent` exists. Configure flags from the chosen client's own documentation. The skill substitutes `{prompt}` with the combined prompt text, `{prompt_file}` with its temporary file and `{findings_file}` with the determined JSON output path. A client can specify `stdin: "{prompt}"` when it accepts the prompt on standard input.

The common prompt is combined with a generated pre-prompt and an optional `resources/reviewer-<client>-<instance>.md`. If the instance-specific prompt is absent, `resources/reviewer-<client>.md` is used when present. The common prompt is always included. These files are relative to the skill itself, including for a global installation.

## Findings and triage

The default source-review path is `.specle/reviews/<change-or-branch-slug>/<qualified-agent>.json` in the resolved control directory. Each reviewer writes directly to its own designated JSON file. The file records the review version, local date and time with time zone, target and revision evidence, client, outcome and evidence-backed findings. Uncommitted and worktree reviews also record a fingerprint identifying the reviewed worktree snapshot. Model and tuning details are included only when the agent reports them.

Reviewers may consider their own earlier review, but not other agents' reviews. After all requested agents finish, the skill collates relevant reviews of the same target, preserving reviewer references and applicable prior decisions using their canonical values: `accept`, `decline`, `defer`, `vary`, `skip`, and `duplicate`. It then hands the results to `triage`. It reports failed or incomplete runs separately from a successful review with no findings. A policy-conflicting recommendation does not remove a real defect from triage.

Triage is also available during planning and Build. Findings about a design or plan can be resolved before implementation, and a no-action triage returns to the interrupted decision point rather than advancing to verification or delivery.

Availability means the configured command is on `PATH` and not disabled. It does not establish authentication, model access, the executable's product identity or enforcement of a read-only boundary. Configure client permissions for the review and inspect any limitations the skill reports.
