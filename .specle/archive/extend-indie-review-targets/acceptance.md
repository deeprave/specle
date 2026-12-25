# Acceptance: extend independent review targets

- [x] **Scenario**: Review a complete change plan
  - **Given**: A user requests review of a change and its planning artifacts
  - **When**: Independent reviewers receive the request
  - **Then**: They assess the requested complete artifacts, their consistency and their alignment, rather than only a Git diff

- [x] **Scenario**: Review a document without Git references
  - **Given**: An identifiable document has no applicable Git base or head
  - **When**: It is reviewed
  - **Then**: The review identifies the document and available evidence without requiring or inventing Git references

- [x] **Scenario**: Review a repository or codebase
  - **Given**: A user requests review of an accessible repository or codebase
  - **When**: The review is prepared
  - **Then**: Reviewers receive the requested repository-wide scope and relevant review focus

- [x] **Scenario**: Keep Git comparison reviews
  - **Given**: A user selects an existing Git comparison or PR target
  - **When**: The review is performed
  - **Then**: The established comparison scope and applicable revision or worktree fingerprint evidence are retained

- [x] **Scenario**: Collate reviews of a non-Git subject
  - **Given**: Independent reviewers examine the same identified non-Git subject and compatible scope
  - **When**: Their findings are collated
  - **Then**: The result retains the reviewers and relevant decisions without assigning the findings to an unrelated change

- [x] **Scenario**: Triage a review unrelated to a current change
  - **Given**: Review findings are not associated with a change in the current codebase
  - **When**: The user triages those findings
  - **Then**: A self-contained record retains the recommendations and dispositions for possible external presentation, and its review directory begins with `-`

- [x] **Scenario**: Review changes in another repository
  - **Given**: The user identifies an accessible branch or PR in another repository
  - **When**: Independent review is requested for those changes
  - **Then**: Reviewers receive the specified repository and comparison scope, with consistently located outputs that do not collide with current-project change directories

- [x] **Scenario**: Handle an unavailable or oversized scope
  - **Given**: The requested subject cannot be accessed or reviewed adequately within the available resources
  - **When**: The skill prepares the review
  - **Then**: It reports the limitation and seeks user direction without silently substituting or narrowing the scope
