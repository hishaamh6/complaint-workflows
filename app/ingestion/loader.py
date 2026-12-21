"""Load complaint text from .txt, .pdf, and .docx files.

Scanned PDFs are out of scope: this loader reads embedded text only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pypdf import PdfReader

SUPPORTED_SUFFIXES = {".txt", ".pdf", ".docx"}


class UnsupportedDocumentError(ValueError):
    """The file suffix is not one of .txt, .pdf, or .docx."""


@dataclass(frozen=True)
class LoadResult:
    path: Path
    text: str | None
    error: str | None


def load_document(path: Path) -> LoadResult:
    """Return extracted text, or an error string. Never raises for a bad file."""
    try:
        text = read_supported_document(path)
    except UnsupportedDocumentError as exc:
        return LoadResult(path=path, text=None, error=str(exc))
    except Exception as exc:
        return LoadResult(
            path=path,
            text=None,
            error=f"Could not read {path.name}: {exc}",
        )
    if text is None or not text.strip():
        return LoadResult(
            path=path,
            text=None,
            error=f"No text extracted from {path.name}",
        )
    return LoadResult(path=path, text=text.strip(), error=None)


def read_supported_document(path: Path) -> str:
    """Read a supported document. Raises UnsupportedDocumentError for other suffixes."""
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedDocumentError(
            f"Unsupported file type '{path.suffix}' for {path.name}. Use .txt, .pdf, or .docx."
        )
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        return _read_pdf(path)
    return _read_docx(path)


def _read_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    return "\n".join(pages)


def _read_docx(path: Path) -> str:
    document = Document(str(path))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)
