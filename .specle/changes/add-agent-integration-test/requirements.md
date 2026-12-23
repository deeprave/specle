# Requirements: Add agent integration test

## Requirement 1: Establish an isolated evaluation project

The evaluation SHALL create a disposable project with a defined goal and a feature roadmap, install Specle into that project, and onboard it using pre-existing settings. It SHALL use a local branch delivery model that merges completed work to the local main branch.

## Requirement 2: Exercise agent-led workflows

The evaluation SHALL start an independent agent and provide the inputs required to define three to five specs, activate them one at a time, implement and complete them. During one main change it SHALL define and complete a bugfix or refactor alongside that change. The scenario SHALL exercise applicable installed skills and preserve the distinction between main and sidecar work.

## Requirement 3: Assess outcomes and intervention

After all planned specs are completed, the evaluation SHALL examine the resulting project against the predefined feature roadmap and determine whether the intended goal was accomplished. It SHALL record the agent session externally to permit an evaluator to identify the amount and nature of corrective action. It SHALL report incomplete or failed runs without presenting them as successful.

## Requirement 4: Keep evaluation practical and isolated

The evaluation SHALL be optional initially, use a disposable project separate from the Specle development checkout, and expose the evidence needed to assess reliability and future CI suitability. The design SHALL determine the example goal, agent interface, input delivery, recording format, assessment method, resource cost and CI suitability.
