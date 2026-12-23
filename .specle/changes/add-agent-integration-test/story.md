# Add agent integration test

## Problem

Specle manages instructions for independent agents, but current automated tests primarily check CLI behavior and guidance content. They cannot show whether a real agent can use the installed skills to deliver a coherent project or how much human correction is needed.

## Outcome

Provide an optional agent integration evaluation that creates a disposable project with a specific feature roadmap, installs Specle, and drives an independent agent through the workflow using supplied inputs. Onboard using pre-existing settings and use local branch delivery, merging completed work to the local main branch.

Define three to five specs and activate and deliver them one at a time. During one change, define and complete a bugfix or refactor alongside the main change. After all specs are complete, evaluate the resulting project against the predefined roadmap and intended goal. Record the agent session externally so an evaluator can determine the amount and nature of corrective intervention.

## Scope and boundaries

Exercise the installed agent-facing skills across the end-to-end lifecycle and assess observable outcomes, including local Git delivery and sidecar handling. Keep the evaluation optional initially while its reliability and suitability for CI are assessed. The disposable project and evaluation recording must be separate from the Specle development checkout.

The example project's goal, roadmap, input script, agent interface, recording format, scoring approach, execution cost, and CI suitability are design decisions to establish before implementation. Avoid requiring a specific agent host unless justified by the design.

## Verification direction

Demonstrate a complete evaluation run that records the initial roadmap, agent inputs and interventions, delivery evidence and final assessment, and reports whether the goal was accomplished. Distinguish agent outcomes from human corrections and report incomplete or failed runs.
