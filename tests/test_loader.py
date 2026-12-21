"""Loader tests. They do not call an LLM."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ingestion.loader import UnsupportedDocumentError, load_document, read_supported_document
from scripts.make_samples import create_samples


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return create_samples(tmp_path)


def test_txt_pdf_and_docx_extract_text(data_dir: Path) -> None:
    billing = load_document(data_dir / "complaint_001.txt")
    vpn = load_document(data_dir / "complaint_002.pdf")
    thanks = load_document(data_dir / "complaint_003.docx")

    assert billing.error is None
    assert "Anita Deshmukh" in (billing.text or "")
    assert vpn.error is None
    assert "Rahul Menon" in (vpn.text or "")
    assert "AUTH_TIMEOUT" in (vpn.text or "")
    assert thanks.error is None
    assert "Priya Shah" in (thanks.text or "")
    assert "not a complaint" in (thanks.text or "").lower()


def test_missing_contact_text_is_present_for_the_model(data_dir: Path) -> None:
    loaded = load_document(data_dir / "complaint_004.txt")
    assert loaded.error is None
    assert "not provided" in (loaded.text or "").lower()
    assert "Wireless Earbuds" in (loaded.text or "")


def test_broken_pdf_returns_an_error_result(data_dir: Path) -> None:
    loaded = load_document(data_dir / "broken.pdf")
    assert loaded.text is None
    assert loaded.error is not None
    assert "broken.pdf" in loaded.error


def test_unsupported_suffix_is_a_clear_error(tmp_path: Path) -> None:
    notes = tmp_path / "notes.csv"
    notes.write_text("not a complaint document", encoding="utf-8")

    with pytest.raises(UnsupportedDocumentError):
        read_supported_document(notes)

    loaded = load_document(notes)
    assert loaded.text is None
    assert loaded.error is not None
    assert ".csv" in loaded.error
