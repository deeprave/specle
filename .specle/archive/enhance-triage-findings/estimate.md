# Estimate: Enhance triage findings

## T-shirt size

M

## Breakdown

- New files: one packaged JSON Schema.
- Modified files: schema registry, schema tests, and installed and blueprint triage and resolve skills.
- Estimated tasks: three implementation slices.
- Key risks: historical compatibility, preserving untrusted-source boundaries, and appending accurate scoped resolution statistics.

## Confidence

Medium: the registry is established, but current review records are flexible and resolution scopes must be explicit.

## Recommendation

Keep this as one change and design its data contract before implementation. Similar work includes the packaged schema registry and existing review-triage changes.
