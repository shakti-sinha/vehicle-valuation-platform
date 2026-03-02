"""
Local backend runner for a quick platform wiring test.

This is not the production server yet.
It is a simple script that calls the backend service with sample input.
"""

import json

from app.backend.service import evaluate_vehicle


def main() -> None:
    """
    Run one sample vehicle evaluation and print the result.
    """
    sample_request = {
        "vehicle_identification_number": "1FTYE1Y89NWX12345",
        "year": 2022,
        "make": "Ford",
        "model": "Transit",
        "trim": "Cargo Van",
        "mileage": 78000,
        "region": "Ontario",
        "condition_score": 7,
        "condition_notes": "Minor body wear and tire wear.",
        "estimated_preparation_cost": 850,
        "desired_sale_timeframe_days": 20,
        "requested_by": "local_test_user",
    }

    result = evaluate_vehicle(sample_request)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
