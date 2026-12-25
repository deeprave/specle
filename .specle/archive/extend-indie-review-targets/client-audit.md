# Independent review exercise

A disposable non-Git project was initialized from the updated blueprints. Junie coordinated Matilda to review a complete document whose requirement contradicted its design. Matilda wrote a schema-valid subject review with a recommendation and no Git metadata. The coordinator used a leading-hyphen review directory and preserved the document. The client was instructed to be read-only, but the boundary was not sandbox-enforced.

A separate standalone triage exercise recorded the simulated user's `accept` decision in the collated finding's `decision` field while retaining the recommendation and leaving the current change unselected. The initial exercise exposed an ambiguous field name; the managed guidance was clarified before the second exercise.

In another disposable fixture, Junie prepared a branch comparison in a different local repository, resolved that repository's actual base and head commits, and selected a leading-hyphen review directory. No reviewer was launched for that preparation check.

A complete change-plan preparation check identified the fixture story, requirements, design, acceptance criteria and tasks, with a prompt focus on their consistency and alignment; no reviewer was launched for that check. A separate output collision fixture placed an unrelated target in the short-digest directory. The coordinator preserved it and selected the full-digest directory without writing or launching a reviewer.

The full suite passed with 683 tests and 7 skips. Ruff, formatting, ty, Vale, CSpell, Markdownlint and blueprint and project validation passed. Repository-wide scope and unavailable or oversized subjects are covered by the managed instructions and schema checks; the live client exercises did not execute those cases end to end.
