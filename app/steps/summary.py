"""Internal summary step. Separate model call from extraction and from the email."""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings, get_settings, redact
from app.llm import build_chat_model
from app.models import CaseExtraction
from app.prompts.summary import REQUIRED_SUMMARY_HEADINGS, SUMMARY_SYSTEM, SUMMARY_USER
from app.steps.email import _message_text

logger = logging.getLogger(__name__)


def generate_summary(text: str, case: CaseExtraction, settings: Settings | None = None) -> str:
    active = settings or get_settings()
    logger.info("stage=summary file=%s status=start", case.source_file)
    model = build_chat_model(active, temperature=0.2)
    messages = [
        SystemMessage(content=SUMMARY_SYSTEM),
        HumanMessage(
            content=SUMMARY_USER.format(extracted=case.model_dump_json(), document=text)
        ),
    ]
    last_error = "The summary missed one or more required headings."
    for attempt in (1, 2):
        try:
            response = model.invoke(messages)
            summary = _message_text(response.content)
        except Exception as exc:
            last_error = redact(str(exc), active)
            logger.warning(
                "stage=summary file=%s status=retry attempt=%s error=%s",
                case.source_file,
                attempt,
                last_error,
            )
        else:
            missing = [heading for heading in REQUIRED_SUMMARY_HEADINGS if heading not in summary]
            if summary and not missing:
                logger.info("stage=summary file=%s status=ok", case.source_file)
                return summary
            last_error = "Missing headings: " + ", ".join(missing or ["empty summary"])
        if attempt == 1:
            messages.append(
                HumanMessage(
                    content=(
                        f"Try again. {last_error}. Keep the five required headings exactly."
                    )
                )
            )
    raise RuntimeError(f"Summary generation failed after retry: {last_error}")
