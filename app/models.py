"""Pydantic contracts for extraction and for each row of the final report."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class YesNo(str, Enum):
    yes = "Yes"
    no = "No"


class ComplaintCategory(str, Enum):
    billing = "Billing"
    technical = "Technical"
    delivery = "Delivery"
    product = "Product"
    other = "Other"


class CaseStatus(str, Enum):
    open = "open"
    resolved = "resolved"
    escalated = "escalated"
    not_a_complaint = "not_a_complaint"


def _blank_to_none(value: object) -> object:
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned.lower() in {
            "",
            "null",
            "none",
            "not provided",
            "n/a",
            "na",
            "not applicable",
            "not yet provided",
        }:
            return None
        return cleaned
    return value


class CaseExtraction(BaseModel):
    """Facts taken from one complaint document. Missing facts stay null."""

    customer_name: str | None = Field(None, description="Customer name exactly as written. Null if absent.")
    email: str | None = Field(
        None,
        description="Email exactly as written. Null if absent, withheld, or marked not provided. Never invent one.",
    )
    phone_number: str | None = Field(
        None,
        description="Phone exactly as written. Null if absent, withheld, or marked not provided. Never invent one.",
    )
    complaint_category: ComplaintCategory = Field(
        description="Billing, Technical, Delivery, Product, or Other. Infer only from the document."
    )
    issue_description: str = Field(description="What the customer reported. If this is not a complaint, say so.")
    resolution_provided: str | None = Field(
        None,
        description="Resolution text from the document. Null if none was provided.",
    )
    complaint: YesNo = Field(description="Yes only when the document is a complaint.")
    escalation_required: YesNo = Field(description="Yes only when the document says escalation is required.")
    supporting_document_available: YesNo = Field(
        description="Yes only when the document says a supporting document or attachment exists."
    )
    overall_case_status: CaseStatus = Field(
        description="open, resolved, escalated, or not_a_complaint."
    )
    source_file: str = Field(
        default="",
        description="Leave blank. The application sets this to the real file name.",
    )

    @field_validator("customer_name", "email", "phone_number", "resolution_provided", mode="before")
    @classmethod
    def empty_contact_is_null(cls, value: object) -> object:
        return _blank_to_none(value)

    @field_validator("complaint_category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().title()
        return value

    @field_validator("complaint", "escalation_required", "supporting_document_available", mode="before")
    @classmethod
    def normalize_yes_no(cls, value: object) -> object:
        if isinstance(value, bool):
            return YesNo.yes if value else YesNo.no
        if isinstance(value, str):
            token = value.strip().lower()
            if token in {"yes", "y", "true"}:
                return YesNo.yes
            if token in {"no", "n", "false"}:
                return YesNo.no
        return value

    @field_validator("overall_case_status", mode="before")
    @classmethod
    def normalize_status(cls, value: object) -> object:
        if isinstance(value, str):
            token = value.strip().lower().replace(" ", "_").replace("-", "_")
            aliases = {
                "closed": CaseStatus.resolved,
                "complete": CaseStatus.resolved,
                "completed": CaseStatus.resolved,
                "in_progress": CaseStatus.open,
                "pending": CaseStatus.open,
                "not_a_complaint": CaseStatus.not_a_complaint,
                "nota_complaint": CaseStatus.not_a_complaint,
                "no_complaint": CaseStatus.not_a_complaint,
            }
            return aliases.get(token, token)
        return value
