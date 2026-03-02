"""
Valuation result schema for the vehicle valuation platform.

This file defines the fixed output shape used by:
- the agent workflow
- the backend service
- the user interface
- decision logs

Why this matters:
A fixed schema keeps outputs consistent, testable, and easier to trust.
"""

from typing import Any


CONFIDENCE_LEVELS = {"high", "medium", "low", "unknown"}


def empty_valuation_result() -> dict[str, Any]:
    """
    Return a blank valuation result with a fixed structure.

    The agent workflow will fill these fields as it runs.
    Keeping all keys present makes it easier for the user interface
    and logging layer to work consistently.
    """
    return {
        "evaluation_identifier": "",
        "vehicle_identification_number": "",
        "vehicle_summary": {
            "year": None,
            "make": "",
            "model": "",
            "trim": "",
            "mileage": None,
            "region": "",
            "condition_score": None,
            "condition_notes": "",
        },
        "estimated_value_range": {
            "lower_estimate": None,
            "upper_estimate": None,
            "currency": "USD",
            "confidence_level": "unknown",
            "comparison_count": 0,
        },
        "adjustment_factors": {
            "mileage_impact": "",
            "condition_impact": "",
            "service_history_impact": "",
            "preparation_cost_impact": "",
            "market_trend_impact": "",
        },
        "recommendation": {
            "timing": "not available",
            "primary_sales_channel": "not available",
            "backup_sales_channel": "not available",
            "recommended_action": "not available",
        },
        "risk_notes": [],
        "data_quality_notes": [],
        "explanation_for_leadership": "",
        "analyst_summary": "",
        "created_timestamp": "",
    }
