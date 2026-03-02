"""
Mock market data connector for local development.

This connector reads comparable sale records from a local JSON file
and filters them to find matches for the requested vehicle.
"""

import json
from typing import Any

from app.backend.config import MOCK_DATA_PATH


def _load_all_comparables() -> list[dict[str, Any]]:
    """
    Load all mock comparable sale records from local JSON.
    """
    file_path = MOCK_DATA_PATH / "comparables.json"
    with file_path.open("r", encoding="utf-8") as file_handle:
        data = json.load(file_handle)

    if not isinstance(data, list):
        raise ValueError("comparables.json must contain a list of comparable sale records.")

    return data


def get_market_comparables(request_data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Return comparable sales matching the requested vehicle.

    Current matching logic (simple first version):
    - same year
    - same make
    - same model
    - same region (matched to comparable 'location')

    Later we can improve this with:
    - trim matching
    - mileage bands
    - date recency filters
    - similarity scoring
    """
    year = request_data.get("year")
    make = (request_data.get("make") or "").strip().lower()
    model = (request_data.get("model") or "").strip().lower()
    region = (request_data.get("region") or "").strip().lower()

    all_comparables = _load_all_comparables()
    matched: list[dict[str, Any]] = []

    for record in all_comparables:
        record_year = record.get("year")
        record_make = str(record.get("make", "")).strip().lower()
        record_model = str(record.get("model", "")).strip().lower()
        record_location = str(record.get("location", "")).strip().lower()

        if year is not None and record_year != year:
            continue
        if make and record_make != make:
            continue
        if model and record_model != model:
            continue
        if region and record_location != region:
            continue

        matched.append(record)

    return matched
