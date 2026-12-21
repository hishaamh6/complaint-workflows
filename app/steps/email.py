"""Customer email step. Separate model call from extraction."""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings, get_settings, redact
from app.llm import build_chat_model
from app.models import CaseExtraction
from app.prompts.email import EMAIL_SYSTEM, EMAIL_USER

logger = logging.getLogger(__name__)


def generate_email(text: str, case: CaseExtraction, settings: Settings | None = None) -> str:
    active = settings or get_settings()
    logger.info("stage=email file=%s status=start", case.source_file)
    model = build_chat_model(active, temperature=0.4)
    messages = [
        SystemMessage(content=EMAIL_SYSTEM),
        HumanMessage(
            content=EMAIL_USER.format(extracted=case.model_dump_json(), document=text)
        ),
    ]
    last_error = "The model returned an empty email."
    for attempt in (1, 2):
        try:
            response = model.invoke(messages)
            email = _message_text(response.content)
        except Exception as exc:
            last_error = redact(str(exc), active)
            logger.warning(
                "stage=email file=%s status=retry attempt=%s error=%s",
                case.source_file,
                attempt,
                last_error,
            )
        else:
            if email:
                logger.info("stage=email file=%s status=ok", case.source_file)
                return email
            last_error = "The model returned an empty email."
        if attempt == 1:
            messages.append(HumanMessage(content=f"Try again. {last_error}"))
    raise RuntimeError(f"Email generation failed after retry: {last_error}")


def _message_text(content: object) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return "\n".join(parts).strip()
    return str(content).strip()
