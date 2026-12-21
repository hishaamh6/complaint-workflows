"""Console and file logging. Log messages must never include API keys."""

from __future__ import annotations

import logging
from pathlib import Path


def setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")

    log_path = log_dir / "app.log"
    has_file = any(
        isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == log_path.resolve()
        for handler in root.handlers
    )
    has_stream = any(
        type(handler) is logging.StreamHandler and not isinstance(handler, logging.FileHandler)
        for handler in root.handlers
    )

    if not has_file:
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    if not has_stream:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        root.addHandler(stream_handler)
