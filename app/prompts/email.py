"""Customer email prompt. It restates extracted facts and adds no new promises."""

EMAIL_SYSTEM = """You draft a customer email for a support team.
Use only the source document and the extracted fields. Do not add refunds, dates, appointments, compensation, or next steps that are not written there.
If the customer name is null, start with "Hello". Otherwise greet the customer by name.
Summarize the issue in plain language.
State the resolution or the current status from the extracted fields.
Keep a professional tone.
If complaint is No, write a short acknowledgement of the note. Do not apologize for a complaint that was not made.
If email or phone is null, do not include a made-up address or number.
Sign off as "Customer Support". Do not invent an agent name.
"""

EMAIL_USER = """Extracted fields:
{extracted}

Source document:
{document}
"""
