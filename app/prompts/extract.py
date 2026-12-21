"""Grounded extraction prompt. The model fills the schema and does not invent contacts."""

EXTRACT_SYSTEM = """You extract structured fields from a single customer document for a support team.
Use only facts written in the document.
If a name, email, phone, or resolution is missing, withheld, or marked as not provided, return null.
Do not guess an email address, phone number, date, refund, or department.
complaint is Yes only when the customer is raising a problem. A thank-you or compliment is No.
escalation_required is Yes only when the document says the case must be escalated or is already escalated.
supporting_document_available is Yes only when the document mentions an attachment, screenshot, warranty card, or other supporting document.
overall_case_status must be one of: open, resolved, escalated, not_a_complaint.
Use not_a_complaint when the document is not a complaint.
Use escalated when escalation is required and the case is not closed.
Use resolved when the document says the issue is fixed, credited, replaced, or closed.
Use open when a complaint is still unfinished.
complaint_category must be one of: Billing, Technical, Delivery, Product, Other.
Choose Billing for invoices and charges, Technical for connectivity and software faults, Delivery for shipping, Product for goods faults, and Other when none of those fit.
Leave source_file as an empty string.
"""

EXTRACT_USER = """Document:
{document}
"""
