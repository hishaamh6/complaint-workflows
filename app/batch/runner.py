"""Process a folder one file at a time. A bad file becomes a CSV error and the batch continues."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from app.batch.report import empty_row, write_report
from app.ingestion.loader import load_document
from app.workflow.pipeline import PipelineFailure, PipelineSuccess, run_pipeline

logger = logging.getLogger(__name__)

PipelineFn = Callable[..., PipelineSuccess | PipelineFailure]


def run_batch(input_dir: Path, output_dir: Path, pipeline: PipelineFn = run_pipeline) -> list[dict[str, str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in input_dir.iterdir() if path.is_file())
    rows: list[dict[str, str]] = []
    for path in files:
        rows.append(_process_file(path, output_dir, pipeline))
    write_report(rows, output_dir / "final_report.csv")
    failures = sum(1 for row in rows if row["error"])
    logger.info("stage=batch status=done files=%s failures=%s", len(rows), failures)
    return rows


def _process_file(path: Path, output_dir: Path, pipeline: PipelineFn) -> dict[str, str]:
    logger.info("stage=load file=%s status=start", path.name)
    loaded = load_document(path)
    if loaded.error or not loaded.text:
        logger.error("stage=load file=%s status=failed error=%s", path.name, loaded.error)
        return empty_row(path.name, loaded.error or "No text extracted")

    logger.info("stage=load file=%s status=ok characters=%s", path.name, len(loaded.text))
    try:
        result = pipeline(loaded.text, path.name)
    except Exception as exc:
        logger.error("stage=pipeline file=%s status=failed error=%s", path.name, exc)
        return empty_row(path.name, str(exc))

    if isinstance(result, PipelineFailure):
        return empty_row(path.name, result.error)

    _write_artifacts(output_dir, path.stem, result)
    logger.info("stage=write file=%s status=ok", path.name)
    return {
        "file_name": path.name,
        "customer": result.extraction.customer_name or "",
        "category": result.extraction.complaint_category.value,
        "complaint": result.extraction.complaint.value,
        "escalation": result.extraction.escalation_required.value,
        "status": result.extraction.overall_case_status.value,
        "email_path": f"customer_emails/{path.stem}.txt",
        "summary_path": f"case_summaries/{path.stem}.md",
        "error": "",
    }


def _write_artifacts(output_dir: Path, stem: str, result: PipelineSuccess) -> None:
    structured = output_dir / "structured_data"
    emails = output_dir / "customer_emails"
    summaries = output_dir / "case_summaries"
    for folder in (structured, emails, summaries):
        folder.mkdir(parents=True, exist_ok=True)
    (structured / f"{stem}.json").write_text(
        result.extraction.model_dump_json(indent=2),
        encoding="utf-8",
    )
    (emails / f"{stem}.txt").write_text(result.email.rstrip() + "\n", encoding="utf-8")
    (summaries / f"{stem}.md").write_text(result.summary.rstrip() + "\n", encoding="utf-8")
