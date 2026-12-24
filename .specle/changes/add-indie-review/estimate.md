# Estimate: independent CLI-agent review

- **T-shirt size:** XL
- **Confidence:** Medium
- **New files:** approximately 5–10 managed skill, user-owned resource, schema or support files; the exact number depends on the agreed execution design.
- **Modified files:** approximately 8–15 distribution, triage, documentation and test files.
- **Estimated tasks:** approximately 12–18 independently verifiable slices.

The work spans multi-client execution, user-owned resource installation, target and revision resolution, concurrent reviewer isolation, versioned findings and evidence-led collation, and a direct triage handoff. The main uncertainties are differences between actual client interfaces, safely preventing duplicate concurrent runs without overcomplicating the workflow, and matching findings and prior decisions without conflating distinct defects.

All eight named client commands are present in this environment, but command availability does not establish their supported invocation or model capabilities. Investigate their actual interfaces before prescribing configurations. Keep additional clients user-configurable without adding code for each one. Agent integration evaluation remains separate work.

Proceed to design. Relevant prior work includes `refactor-common-workflows` for reusable guidance distribution, `add-specle-update` and `refactor-specle-update` for installation and user-owned content, and existing review and triage workflows for evidence and decisions. Avoid dividing the requested end-to-end review workflow merely to meet a size estimate.
