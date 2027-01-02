# Acceptance scenarios

- [x] **Scenario**: Finish a new review dispatch
  - **Given**: An accepted or varied review follow-up has completed
  - **When**: Its dispatch outcome is recorded
  - **Then**: The recorded dispatch state is `completed` and the follow-up is treated as settled

- [x] **Scenario**: Read an existing dispatch
  - **Given**: A review record contains the historical dispatch state `complete`
  - **When**: Validation or a review workflow checks the record
  - **Then**: It treats that state identically to `completed` without requiring the record to be rewritten

- [x] **Scenario**: Reconcile a mixed review record
  - **Given**: Settled dispatches in a review record use both supported spellings
  - **When**: Resolve reconciles the record or retries a prior resolution
  - **Then**: It counts each completed dispatch once and does not dispatch it again or duplicate resolution history

- [x] **Scenario**: Preserve unsettled findings
  - **Given**: An accepted or varied finding has a pending, failed, malformed or unknown dispatch state
  - **When**: A validator or workflow assesses the review
  - **Then**: It does not treat that finding as settled or bypass the applicable review and delivery safeguards

- [x] **Scenario**: Preserve other completion states
  - **Given**: A change uses the `complete` lifecycle state or a pause marker uses its own `complete` recovery state
  - **When**: Review-dispatch compatibility is applied
  - **Then**: Those distinct states and the `complete` skill or command retain their established meanings

- [x] **Scenario**: Work across installation versions
  - **Given**: Existing records may be read by installations that predate `completed`
  - **When**: The new review-dispatch behavior is introduced
  - **Then**: Its backwards compatibility and any limitations of older readers are documented without a mandatory historical rewrite

- [x] **Scenario**: Record verification and review results
  - **Given**: Verification or review records a pass or failure
  - **When**: A new result is recorded
  - **Then**: It uses `passed` or `failed` as applicable, while old `pass` and `fail` results retain the same behavior

- [x] **Scenario**: Preserve failed verification safeguards
  - **Given**: Verification is recorded as `fail` or `failed`
  - **When**: Lifecycle routing considers a verification hand-off
  - **Then**: Neither spelling is treated as passed or bypasses the existing failure safeguard
