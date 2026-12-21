"""Run the complaint batch: load, extract, email, summary, CSV."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from app.batch.runner import run_batch
from app.config import ConfigError, get_settings
from app.logging_setup import setup_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Process complaint documents into structured data, emails, summaries, and a CSV report."
    )
    parser.add_argument("--input", default="data", help="Folder of complaint documents.")
    parser.add_argument("--output", default="output", help="Folder for JSON, emails, summaries, and CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(Path("logs"))
    input_dir = Path(args.input)
    output_dir = Path(args.output)
    if not input_dir.is_dir():
        logger.error("stage=batch status=failed error=Input folder does not exist: %s", input_dir)
        return 1

    try:
        get_settings().require_llm()
    except ConfigError as exc:
        logger.error("stage=batch status=failed error=%s", exc)
        return 1

    rows = run_batch(input_dir, output_dir)
    failures = [row for row in rows if row["error"]]
    logger.info(
        "stage=batch status=finished files=%s failures=%s report=%s",
        len(rows),
        len(failures),
        output_dir / "final_report.csv",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
