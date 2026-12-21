"""Orchestration: extract first, then email and summary together."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from app.config import Settings, get_settings, redact
from app.models import CaseExtraction
from app.steps.email import generate_email
from app.steps.extract import ExtractResult, extract_case
from app.steps.summary import generate_summary

logger = logging.getLogger(__name__)

ExtractFn = Callable[..., ExtractResult]
EmailFn = Callable[..., str]
SummaryFn = Callable[..., str]


@dataclass(frozen=True)
class PipelineSuccess:
    extraction: CaseExtraction
    email: str
    summary: str


@dataclass(frozen=True)
class PipelineFailure:
    error: str


def run_pipeline(
    text: str,
    source_file: str,
    *,
    settings: Settings | None = None,
    extract_fn: ExtractFn | None = None,
    email_fn: EmailFn | None = None,
    summary_fn: SummaryFn | None = None,
) -> PipelineSuccess | PipelineFailure:
    """Run three AI tasks. Email and summary start only after extraction succeeds."""
    extract = extract_fn or (lambda body, name: extract_case(body, name, settings))
    email = email_fn or (lambda body, case: generate_email(body, case, settings))
    summary = summary_fn or (lambda body, case: generate_summary(body, case, settings))

    logger.info("stage=pipeline file=%s status=start", source_file)
    extracted = extract(text, source_file)
    if extracted.error or extracted.case is None:
        error = extracted.error or "Extraction failed"
        logger.error("stage=pipeline file=%s status=failed error=%s", source_file, error)
        return PipelineFailure(error=error)

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            email_future = pool.submit(email, text, extracted.case)
            summary_future = pool.submit(summary, text, extracted.case)
            email_text = email_future.result()
            summary_text = summary_future.result()
    except Exception as exc:
        message = redact(str(exc), settings or get_settings())
        logger.error("stage=pipeline file=%s status=failed error=%s", source_file, message)
        return PipelineFailure(error=message)

    logger.info("stage=pipeline file=%s status=ok", source_file)
    return PipelineSuccess(extraction=extracted.case, email=email_text, summary=summary_text)
