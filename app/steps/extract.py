"""Structured extraction step. One validation retry, then a recorded failure."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings, get_settings, redact
from app.llm import build_chat_model
from app.models import CaseExtraction
from app.prompts.extract import EXTRACT_SYSTEM, EXTRACT_USER

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExtractResult:
    case: CaseExtraction | None
    error: str | None


def extract_case(text: str, source_file: str, settings: Settings | None = None) -> ExtractResult:
    active = settings or get_settings()
    logger.info("stage=extract file=%s status=start", source_file)
    model = build_chat_model(active, temperature=0)
    structured = model.with_structured_output(CaseExtraction)
    messages: list[SystemMessage | HumanMessage] = [
        SystemMessage(content=EXTRACT_SYSTEM),
        HumanMessage(content=EXTRACT_USER.format(document=text)),
    ]
    last_error = "The model returned no valid object."
    for attempt in (1, 2):
        try:
            parsed = structured.invoke(messages)
            case = parsed if isinstance(parsed, CaseExtraction) else CaseExtraction.model_validate(parsed)
        except Exception as exc:
            last_error = redact(str(exc), active)
            logger.warning(
                "stage=extract file=%s status=retry attempt=%s error=%s",
                source_file,
                attempt,
                last_error,
            )
        else:
            case.source_file = source_file
            logger.info("stage=extract file=%s status=ok", source_file)
            return ExtractResult(case=case, error=None)
        if attempt == 1:
            messages.append(
                HumanMessage(
                    content=(
                        "The previous answer failed validation: "
                        f"{last_error}. Return one valid object. Use null for missing facts."
                    )
                )
            )
    logger.error("stage=extract file=%s status=failed error=%s", source_file, last_error)
    return ExtractResult(case=None, error=f"Extraction failed after retry: {last_error}")
