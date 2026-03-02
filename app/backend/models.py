"""
Input and data model helpers for the vehicle valuation platform.

This file starts with a simple request template for a single
vehicle evaluation. We keep it lightweight first, then add
validation and stronger typing later.
"""

from typing import Any


REQUIRED_VEHICLE_INPUT_FIELDS = {
    "vehicle_identification_number",
    "mileage",
    "region",
}


def empty_vehicle_evaluation_request() -> dict[str, Any]:
    """
    Return a blank request template for one vehicle valuation.

    Why this exists:
    - keeps request shape consistent across the user interface and backend
    - makes testing easier
    - gives us a clear place to add validation rules later
    """
    return {
        "vehicle_identification_number": "",
        "year": None,
        "make": "",
        "model": "",
        "trim": "",
        "mileage": None,
        "region": "",
        "condition_score": None,
        "condition_notes": "",
        "estimated_preparation_cost": None,
        "desired_sale_timeframe_days": None,
        "requested_by": "",
        "request_timestamp": "",
    }
