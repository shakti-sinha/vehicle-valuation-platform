"""
Local web application programming interface for the vehicle valuation platform.

This file exposes backend endpoints that other clients can call.
"""

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.backend.service import evaluate_vehicle
from app.backend.api_models import (
    VehicleEvaluationRequestModel,
    VehicleEvaluationResponseModel,
)

app = FastAPI(title="Vehicle Valuation Platform API", version="0.1.0")

# Cross-Origin Resource Sharing for local development front-ends
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",   # common React local port
        "http://127.0.0.1:3000",
        "http://localhost:8501",   # Streamlit local port
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """
    Simple health check endpoint.
    """
    return {"status": "ok", "service": "vehicle-valuation-platform"}


def _validate_evaluation_request(request_data: dict[str, Any]) -> None:
    """
    Basic validation for required request fields.

    Raises:
        HTTPException: If required fields are missing or invalid.
    """
    required_text_fields = [
        "vehicle_identification_number",
        "make",
        "model",
    ]

    missing_fields: list[str] = []

    for field_name in required_text_fields:
        field_value = request_data.get(field_name)
        if not isinstance(field_value, str) or not field_value.strip():
            missing_fields.append(field_name)

    year_value = request_data.get("year")
    if not isinstance(year_value, int):
        missing_fields.append("year")

    if missing_fields:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Missing or invalid required fields.",
                "required_fields": [
                    "vehicle_identification_number",
                    "year",
                    "make",
                    "model",
                ],
                "invalid_fields": missing_fields,
            },
        )


@app.post("/evaluate", response_model=VehicleEvaluationResponseModel)
def evaluate(
    request_data: VehicleEvaluationRequestModel,
) -> VehicleEvaluationResponseModel:
    """
    Evaluate one vehicle and return a structured valuation result.
    """
    request_dict = request_data.model_dump()
    _validate_evaluation_request(request_dict)
    result = evaluate_vehicle(request_dict)
    return VehicleEvaluationResponseModel(**result)
