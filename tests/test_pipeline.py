"""Pipeline order without calling a model."""

from __future__ import annotations

from app.models import CaseExtraction, CaseStatus, ComplaintCategory, YesNo
from app.steps.extract import ExtractResult
from app.workflow.pipeline import PipelineSuccess, run_pipeline


def test_email_and_summary_run_only_after_extraction() -> None:
    calls: list[str] = []

    def extract_fn(text: str, source_file: str) -> ExtractResult:
        calls.append("extract")
        assert text == "source"
        assert source_file == "complaint_004.txt"
        return ExtractResult(
            case=CaseExtraction(
                customer_name="Walk-in customer",
                email=None,
                phone_number=None,
                complaint_category=ComplaintCategory.product,
                issue_description="Left earbud does not charge.",
                resolution_provided=None,
                complaint=YesNo.yes,
                escalation_required=YesNo.no,
                supporting_document_available=YesNo.no,
                overall_case_status=CaseStatus.open,
                source_file=source_file,
            ),
            error=None,
        )

    def email_fn(text: str, case: CaseExtraction) -> str:
        assert calls[0] == "extract"
        calls.append("email")
        assert case.email is None
        assert text == "source"
        return "Hello\n\nWe have your earbud case.\n\nCustomer Support"

    def summary_fn(text: str, case: CaseExtraction) -> str:
        assert calls[0] == "extract"
        calls.append("summary")
        assert case.phone_number is None
        assert text == "source"
        return "\n".join(
            [
                "## Case overview",
                "Open product case.",
                "## Key issue",
                "Left earbud does not charge.",
                "## Action taken",
                "Device is with the service desk.",
                "## Current status",
                "Open.",
                "## Recommended next action",
                "Continue the case already described.",
            ]
        )

    result = run_pipeline(
        "source",
        "complaint_004.txt",
        extract_fn=extract_fn,
        email_fn=email_fn,
        summary_fn=summary_fn,
    )

    assert isinstance(result, PipelineSuccess)
    assert calls[0] == "extract"
    assert set(calls[1:]) == {"email", "summary"}
    assert result.extraction.customer_name == "Walk-in customer"


def test_failed_extraction_does_not_call_later_steps() -> None:
    calls: list[str] = []

    def extract_fn(text: str, source_file: str) -> ExtractResult:
        calls.append("extract")
        return ExtractResult(case=None, error="schema invalid")

    def email_fn(text: str, case: CaseExtraction) -> str:
        calls.append("email")
        return "should not run"

    def summary_fn(text: str, case: CaseExtraction) -> str:
        calls.append("summary")
        return "should not run"

    result = run_pipeline(
        "source",
        "complaint_001.txt",
        extract_fn=extract_fn,
        email_fn=email_fn,
        summary_fn=summary_fn,
    )

    assert result.error == "schema invalid"
    assert calls == ["extract"]
