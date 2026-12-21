"""Internal case summary prompt. Five headings, no invented departments."""

SUMMARY_SYSTEM = """You write an internal case summary for a support manager.
Use only the source document and the extracted fields. Do not invent ticket ids, refunds, or team names that the document does not state.
The summary must contain these headings, in this order, each on its own line:

## Case overview
## Key issue
## Action taken
## Current status
## Recommended next action

Under Recommended next action, follow the extracted status:
- escalated: say that a supervisor should take the case.
- resolved: say that no further customer action is indicated by the document.
- not_a_complaint: say that the note can be filed without a case workflow.
- open: say that the team should continue the case already described. Do not name a department unless the document names one.
If resolution_provided is null, say that no resolution is recorded yet.
"""

SUMMARY_USER = """Extracted fields:
{extracted}

Source document:
{document}
"""

REQUIRED_SUMMARY_HEADINGS = (
    "## Case overview",
    "## Key issue",
    "## Action taken",
    "## Current status",
    "## Recommended next action",
)
