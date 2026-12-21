"""Write final_report.csv from one row per input file."""

from __future__ import annotations

import csv
from pathlib import Path

COLUMNS = (
    "file_name",
    "customer",
    "category",
    "complaint",
    "escalation",
    "status",
    "email_path",
    "summary_path",
    "error",
)


def empty_row(file_name: str, error: str) -> dict[str, str]:
    return {
        "file_name": file_name,
        "customer": "",
        "category": "",
        "complaint": "",
        "escalation": "",
        "status": "",
        "email_path": "",
        "summary_path": "",
        "error": error,
    }


def write_report(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
