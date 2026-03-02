"""
Mock service history connector for local development.

This connector reads service history records from a local JSON file
and returns the matching record for a given vehicle identification number.
"""

import json
from typing import Any

from app.backend.config import MOCK_DATA_PATH


def _load_all_service_history_records() -> list[dict[str, Any]]:
    """
    Load all mock service history records from local JSON.
    """
    file_path = MOCK_DATA_PATH / "service_history.json"
    with file_path.open("r", encoding="utf-8") as file_handle:
        data = json.load(file_handle)

    if not isinstance(data, list):
        raise ValueError("service_history.json must contain a list of service history records.")

    return data


def get_service_history_record(vehicle_identification_number: str) -> dict[str, Any] | None:
    """
    Return the matching service history record for a vehicle identification number.

    Matching is case-insensitive and whitespace-safe.
    """
    normalized_vin = (vehicle_identification_number or "").strip().lower()
    if not normalized_vin:
        return None

    all_records = _load_all_service_history_records()

    for record in all_records:
        record_vin = str(record.get("vehicle_identification_number", "")).strip().lower()
        if record_vin == normalized_vin:
            return record

    return None
