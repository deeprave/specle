# Add Specle polish

Tidy loose ends in Specle’s documentation and workflow guidance. Update the project technology guidance so its runtime dependency list reflects `pyproject.toml`, including `filelock` and `packaging`. Align the reusable `resolve` skill with project delivery guidance: projects determine when review decisions are communicated and whether review threads are resolved, with any user decision required by that guidance honoured. Surface `resolve` as the next action when pending review responses are ready to reconcile, after PR follow-up is committed and recorded sidecar follow-up is complete or jointly committed on the same delivery. Block premature completion and resume eligible deferred define routes.

Improve the `specle` workflow overview by presenting the status and skill flow as a compact vertical Mermaid diagram or flowchart, with review feedback on the left where the renderer permits, skill names visually distinct, and host scrolling and zoom where available. Include the skills that move work through the lifecycle and the review feedback loop from `triage` through `resolve` and `revise` back to the appropriate work. The diagram should reflect actual supported lifecycle paths and distinguish applicable variations rather than imply that every kind follows the same route.

The `specle` skill should also provide focused help for a named installed skill, describing its purpose and supported modes or options. For example, `specle syncspecs` should explain `syncspecs` and its `preview` mode without invoking that skill.

Restore the shared `.specle/.gitignore` rules for the current selectors, all top-level JSON, lock and temporary files, and the `/reviews/` directory. Apply the same rules to `specle init` and update while preserving existing user rules in installed projects.

Keep this work independent of `add-session-skill`. Verify dependency documentation against the package metadata, exercise the resolve guidance against project timing and thread-resolution choices, check the diagram against lifecycle and skill declarations, and exercise named help against installed skill guidance.
