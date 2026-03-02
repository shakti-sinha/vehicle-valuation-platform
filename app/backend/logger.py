"""
Decision logging helpers for the vehicle valuation platform.

This module writes one log record per evaluation so we can
trace what was requested, what was returned, and when.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.backend.config import LOGS_PATH, ensure_storage_paths


def utc_now_iso() -> str:
    """
    Return current time in UTC in ISO format.
    """
    return datetime.now(timezone.utc).isoformat()


def _log_file_path() -> Path:
    """
    Return today's log file path.

    We use one file per day to keep logs manageable.
    """
    ensure_storage_paths()
    date_part = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return LOGS_PATH / f"evaluations-{date_part}.jsonl"


def write_decision_log(record: dict[str, Any]) -> None:
    """
    Append one decision record to the daily log file.

    File format: JSON Lines (one JSON object per line).
    This is easy to append and easy to parse later.
    """
    path = _log_file_path()

    if "logged_at_utc" not in record:
        record["logged_at_utc"] = utc_now_iso()

    with path.open("a", encoding="utf-8") as file_handle:
        file_handle.write(json.dumps(record, ensure_ascii=False))
        file_handle.write("\n")
