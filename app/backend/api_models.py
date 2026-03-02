"""
Application programming interface models for request and response typing.

These models improve validation and generated documentation for FastAPI.
"""

from typing import Any

from pydantic import BaseModel, Field


class VehicleEvaluationRequestModel(BaseModel):
    """
    Request model for vehicle valuation endpoint.
    """

    vehicle_identification_number: str = Field(..., min_length=1)
    year: int
    make: str = Field(..., min_length=1)
    model: str = Field(..., min_length=1)

    trim: str | None = None
    mileage: int | None = None
    region: str | None = None
    condition_score: int | None = None
    condition_notes: str | None = None
    estimated_preparation_cost: float | int | None = None
    desired_sale_timeframe_days: int | None = None
    requested_by: str | None = None
    request_timestamp: str | None = None


class VehicleEvaluationResponseModel(BaseModel):
    """
    Flexible response model for the current valuation engine.

    For now, we keep this broad so it matches the existing output dictionary.
    Later we can fully type every nested field.
    """

    model_config = {"extra": "allow"}

    evaluation_identifier: str
    vehicle_identification_number: str
    vehicle_summary: dict[str, Any]
    estimated_value_range: dict[str, Any]
    adjustment_factors: dict[str, Any]
    recommendation: dict[str, Any]
    risk_notes: list[Any]
    data_quality_notes: list[Any]
    explanation_for_leadership: str
    analyst_summary: str
    created_timestamp: str
