"""Batch outputs with a fake pipeline, so the test does not spend API calls."""

from __future__ import annotations

from pathlib import Path

from app.batch.runner import run_batch
from app.models import CaseExtraction, CaseStatus, ComplaintCategory, YesNo
from app.steps.extract import ExtractResult
from app.workflow.pipeline import PipelineSuccess, run_pipeline
from scripts.make_samples import create_samples


def test_batch_writes_artifacts_and_records_broken_pdf(tmp_path: Path) -> None:
    data_dir = create_samples(tmp_path / "data")
    output_dir = tmp_path / "output"

    def pipeline(text: str, source_file: str) -> PipelineSuccess:
        return run_pipeline(
            text,
            source_file,
            extract_fn=lambda body, name: ExtractResult(
                case=CaseExtraction(
                    customer_name="Sample Customer",
                    email=None,
                    phone_number=None,
                    complaint_category=ComplaintCategory.other,
                    issue_description=body[:80],
                    resolution_provided=None,
                    complaint=YesNo.yes,
                    escalation_required=YesNo.no,
                    supporting_document_available=YesNo.no,
                    overall_case_status=CaseStatus.open,
                    source_file=name,
                ),
                error=None,
            ),
            email_fn=lambda body, case: "Hello\n\nCustomer Support",
            summary_fn=lambda body, case: "\n".join(
                [
                    "## Case overview",
                    "Overview",
                    "## Key issue",
                    "Issue",
                    "## Action taken",
                    "None recorded",
                    "## Current status",
                    "Open",
                    "## Recommended next action",
                    "Continue the case.",
                ]
            ),
        )

    rows = run_batch(data_dir, output_dir, pipeline=pipeline)
    by_name = {row["file_name"]: row for row in rows}

    assert by_name["broken.pdf"]["error"]
    assert by_name["broken.pdf"]["email_path"] == ""
    assert (output_dir / "structured_data" / "complaint_001.json").is_file()
    assert (output_dir / "customer_emails" / "complaint_002.txt").is_file()
    assert (output_dir / "case_summaries" / "complaint_003.md").is_file()
    report = (output_dir / "final_report.csv").read_text(encoding="utf-8")
    assert "file_name" in report
    assert "complaint_004.txt" in report
    assert "broken.pdf" in report
    saved = (output_dir / "structured_data" / "complaint_004.json").read_text(encoding="utf-8")
    assert '"email": null' in saved
    assert '"phone_number": null' in saved
