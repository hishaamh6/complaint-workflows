"""Schema coercion that keeps missing contacts null."""

from app.models import CaseExtraction, CaseStatus, ComplaintCategory, YesNo


def test_not_provided_contacts_become_null() -> None:
    case = CaseExtraction.model_validate(
        {
            "customer_name": "Walk-in customer",
            "email": "not provided",
            "phone_number": "N/A",
            "complaint_category": "product",
            "issue_description": "Left earbud does not charge.",
            "resolution_provided": "not yet provided",
            "complaint": "yes",
            "escalation_required": "no",
            "supporting_document_available": False,
            "overall_case_status": "pending",
        }
    )
    assert case.email is None
    assert case.phone_number is None
    assert case.resolution_provided is None
    assert case.complaint_category is ComplaintCategory.product
    assert case.complaint is YesNo.yes
    assert case.escalation_required is YesNo.no
    assert case.supporting_document_available is YesNo.no
    assert case.overall_case_status is CaseStatus.open
