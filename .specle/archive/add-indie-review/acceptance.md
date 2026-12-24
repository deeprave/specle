# Acceptance: independent CLI-agent review

- [x] **Scenario**: User-owned review resources survive updates
  - **Given**: A project has edited its reviewer configuration and prompts
  - **When**: Specle updates the installed skill
  - **Then**: Existing resources remain unchanged and missing resources are supplied

- [x] **Scenario**: List and select available agents
  - **Given**: A client has several configured instances with different availability
  - **When**: The user lists agents or selects the client and an instance
  - **Then**: Availability is reported and each selected enabled, available instance runs at most once

- [x] **Scenario**: Resolve and review a target independently
  - **Given**: Several configured agents are requested for a supported review target
  - **When**: `indie-review` dispatches the review
  - **Then**: Each agent receives the resolved target and composed prompt independently and writes its designated JSON file

- [x] **Scenario**: Prefer an instance-specific prompt
  - **Given**: Common, client-specific and instance-specific reviewer prompts exist
  - **When**: The skill prepares the instance's prompt
  - **Then**: It combines the pre-prompt and common prompt with the instance-specific prompt and supplies the resolved prompt path where configured

- [x] **Scenario**: Record and repeat a review
  - **Given**: An agent has previously reviewed the same target
  - **When**: It performs another review
  - **Then**: Its stable JSON file records an incremented version, local timestamp with timezone, target and revision evidence, client, outcome and evidence-backed findings

- [x] **Scenario**: Collate duplicate and previously triaged findings
  - **Given**: Several reviews of the same target report the same defect and some findings have prior decisions
  - **When**: `indie-review` collates the results
  - **Then**: It retains contributing reviewer references and relevant decisions and passes the result to triage

- [x] **Scenario**: Retain a defect with an unsuitable recommendation
  - **Given**: A reviewer identifies a real bug but recommends a fix that conflicts with project policy
  - **When**: The finding is prepared for triage
  - **Then**: The bug remains visible and a compliant alternative can be considered as a vary decision

- [x] **Scenario**: Report a failed review
  - **Given**: A requested review fails, is interrupted or produces invalid JSON
  - **When**: Its results are collected
  - **Then**: The failure is reported distinctly from a successful review with no findings

- [x] **Scenario**: Triage evidence at an early decision point
  - **Given**: Findings concern an active change's plan or build alignment
  - **When**: The findings are triaged and any accepted decisions are resolved
  - **Then**: The appropriate revision or deferral occurs and the change resumes at the applicable stage without being promoted to delivery

- [x] **Scenario**: Identify a reviewed worktree snapshot
  - **Given**: A review targets uncommitted or worktree changes
  - **When**: Its source review is validated
  - **Then**: The review includes the fingerprint identifying the worktree snapshot
