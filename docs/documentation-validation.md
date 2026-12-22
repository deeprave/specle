# Documentation validation

Readable documentation should fit its intended audience, explain the relevant workflow and remain consistent with the implementation. Project guidance determines which checks are required for a documentation change.

Automated checks can identify formatting, spelling and prose issues. For example, this repository uses Markdownlint, cspell and Vale through its pre-commit configuration. Run the checks configured for the target project and inspect their output; a passing tool does not establish that an explanation is accurate or easy to follow.

Manual review can inspect rendered Markdown as well as the source. Where useful, render Markdown to PDF to review the document as a reader would see it. PDF rendering is optional and does not replace the project's validation or review requirements.
