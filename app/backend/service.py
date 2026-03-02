"""
Backend valuation service for the vehicle valuation platform.

This version:
- builds a valuation result from mock comparable sales
- applies simple mileage / condition / preparation cost / market trend / service history adjustments
- applies decision logic (sell / hold / manual review) using app.backend.decision_logic
- is defensive about connector imports and request object shapes
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from agents.schemas.valuation_result_schema import empty_valuation_result
from app.backend.decision_logic import apply_decision_to_result


# -----------------------------
# Small helpers
# -----------------------------
def _to_dict(request: Any) -> dict[str, Any]:
    """
    Convert request object to dict.
    Supports:
    - plain dict
    - pydantic v2 (.model_dump)
    - pydantic v1 (.dict)
    - simple object with attributes
    """
    if isinstance(request, dict):
        return request

    if hasattr(request, "model_dump"):
        return request.model_dump()

    if hasattr(request, "dict"):
        return request.dict()

    # Fallback for simple objects
    possible_fields = [
        "vehicle_identification_number",
        "year",
        "make",
        "model",
        "trim",
        "mileage",
        "region",
        "condition_score",
        "condition_notes",
        "estimated_preparation_cost",
        "desired_sale_timeframe_days",
        "requested_by",
        "request_timestamp",
    ]
    out: dict[str, Any] = {}
    for field in possible_fields:
        out[field] = getattr(request, field, None)
    return out


def _safe_int(value: Any, default: int | None = None) -> int | None:
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _round_int(value: float) -> int:
    # standard rounding to nearest int
    return int(round(value))


# -----------------------------
# Connector loading with fallbacks
# -----------------------------
def _load_matching_comparables(request_data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Try connector function first, otherwise read from JSON directly.
    Matching rule (simple exact match):
    - year
    - make
    - model
    - trim
    - location == region
    """
    # Try several connector function names (in case your file differs)
    try:
        from connectors.market_data import mock_market_connector as market_connector  # type: ignore

        for fn_name in [
            "get_matching_comparables",
            "find_matching_comparables",
            "get_market_comparables",
            "load_matching_comparables",
        ]:
            if hasattr(market_connector, fn_name):
                fn = getattr(market_connector, fn_name)
                try:
                    # try request dict input
                    result = fn(request_data)
                    if isinstance(result, list):
                        return result
                except TypeError:
                    # try named args
                    result = fn(
                        year=request_data.get("year"),
                        make=request_data.get("make"),
                        model=request_data.get("model"),
                        trim=request_data.get("trim"),
                        region=request_data.get("region"),
                    )
                    if isinstance(result, list):
                        return result
    except Exception:
        pass

    # JSON fallback
    import json
    from pathlib import Path

    path = Path("data/mock/comparables.json")
    if not path.exists():
        return []

    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []

    year = request_data.get("year")
    make = _safe_str(request_data.get("make")).strip().lower()
    model = _safe_str(request_data.get("model")).strip().lower()
    trim = _safe_str(request_data.get("trim")).strip().lower()
    region = _safe_str(request_data.get("region")).strip().lower()

    matches: list[dict[str, Any]] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        if rec.get("year") != year:
            continue
        if _safe_str(rec.get("make")).strip().lower() != make:
            continue
        if _safe_str(rec.get("model")).strip().lower() != model:
            continue
        if _safe_str(rec.get("trim")).strip().lower() != trim:
            continue
        if _safe_str(rec.get("location")).strip().lower() != region:
            continue
        matches.append(rec)
    return matches


def _load_service_history_record(vin: str) -> dict[str, Any] | None:
    """
    Try service connector first, otherwise read from JSON directly.
    """
    # Try connector import
    try:
        from connectors.service_history.mock_service_connector import get_service_history_record  # type: ignore

        result = get_service_history_record(vin)
        if isinstance(result, dict):
            return result
    except Exception:
        pass

    # JSON fallback
    import json
    from pathlib import Path

    path = Path("data/mock/service_history.json")
    if not path.exists():
        return None

    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

    for rec in records:
        if isinstance(rec, dict) and rec.get("vehicle_identification_number") == vin:
            return rec
    return None


# -----------------------------
# Adjustment logic (simple demo rules)
# -----------------------------
def _apply_mileage_adjustment(
    lower_estimate: int,
    upper_estimate: int,
    request_mileage: int | None,
    comparables: list[dict[str, Any]],
) -> tuple[int, int, str]:
    if request_mileage is None or not comparables:
        return lower_estimate, upper_estimate, "Not applied yet (missing mileage or comparables)."

    comparable_mileages = [
        _safe_int(rec.get("mileage"))
        for rec in comparables
        if _safe_int(rec.get("mileage")) is not None
    ]
    comparable_mileages = [m for m in comparable_mileages if m is not None]

    if not comparable_mileages:
        return lower_estimate, upper_estimate, "Not applied yet (no comparable mileage values)."

    avg_mileage = int(sum(comparable_mileages) / len(comparable_mileages))
    mileage_difference = request_mileage - avg_mileage

    # Simple rule: 10 currency units per 100 miles (or equivalent unit)
    # Lower mileage than average should increase value.
    # If request mileage is lower => difference negative => adjustment positive.
    mileage_adjustment = _round_int(-(mileage_difference / 100.0) * 10.0)

    new_lower = lower_estimate + mileage_adjustment
    new_upper = upper_estimate + mileage_adjustment

    text = (
        f"Average comparable mileage: {avg_mileage}. "
        f"Requested vehicle mileage difference: {mileage_difference}. "
        f"Applied mileage adjustment: {mileage_adjustment}."
    )
    return new_lower, new_upper, text


def _apply_condition_adjustment(
    lower_estimate: int,
    upper_estimate: int,
    condition_score: int | None,
) -> tuple[int, int, str]:
    if condition_score is None:
        return lower_estimate, upper_estimate, "Not applied yet (condition score missing)."

    baseline = 7
    condition_difference = condition_score - baseline

    # Simple rule: 250 per point
    condition_adjustment = condition_difference * 250

    new_lower = lower_estimate + condition_adjustment
    new_upper = upper_estimate + condition_adjustment

    text = (
        f"Condition score baseline: {baseline}. "
        f"Requested condition score difference: {condition_difference}. "
        f"Applied condition adjustment: {condition_adjustment}."
    )
    return new_lower, new_upper, text


def _apply_preparation_cost_adjustment(
    lower_estimate: int,
    upper_estimate: int,
    estimated_preparation_cost: int | None,
) -> tuple[int, int, str]:
    if estimated_preparation_cost is None:
        return lower_estimate, upper_estimate, "Not applied yet (preparation cost not provided)."

    prep_cost = max(0, estimated_preparation_cost)
    new_lower = lower_estimate - prep_cost
    new_upper = upper_estimate - prep_cost

    text = (
        f"Estimated preparation cost provided: {prep_cost}. "
        f"Applied preparation cost adjustment: -{prep_cost}."
    )
    return new_lower, new_upper, text


def _apply_market_trend_adjustment(
    lower_estimate: int,
    upper_estimate: int,
    desired_sale_timeframe_days: int | None,
) -> tuple[int, int, str]:
    """
    Simple demo rule:
    - up to 20 days are considered
    - 0.05% decrease per day
    - so 20 days => 1.00%
    """
    if desired_sale_timeframe_days is None:
        return lower_estimate, upper_estimate, "Not applied yet (desired sale timeframe not provided)."

    days_input = max(0, desired_sale_timeframe_days)
    days_capped = min(days_input, 20)
    percent_decrease = days_capped * 0.05  # 20 -> 1.00%

    multiplier = 1.0 - (percent_decrease / 100.0)
    new_lower = _round_int(lower_estimate * multiplier)
    new_upper = _round_int(upper_estimate * multiplier)

    text = (
        f"Desired sale timeframe: {days_input} days (capped at {days_capped} days for this version). "
        f"Applied market trend decrease: {percent_decrease:.2f}%."
    )
    return new_lower, new_upper, text


def _apply_service_history_adjustment(
    lower_estimate: int,
    upper_estimate: int,
    service_record: dict[str, Any] | None,
) -> tuple[int, int, str]:
    if not service_record:
        return lower_estimate, upper_estimate, "Not applied yet (service history connector not connected)."

    maintenance_score = _safe_int(service_record.get("maintenance_compliance_score"), 7)
    open_recalls = _safe_int(service_record.get("open_recalls"), 0)
    last_service_days_ago = _safe_int(service_record.get("last_service_days_ago"), 0)

    # Baselines and simple scoring rules
    maintenance_baseline = 7
    maintenance_score_difference = (maintenance_score or maintenance_baseline) - maintenance_baseline
    maintenance_adjustment = maintenance_score_difference * 200

    recalls_penalty = -(open_recalls or 0) * 300

    # Penalty only if service is stale in this simple version
    if last_service_days_ago is None:
        last_service_penalty = 0
    elif last_service_days_ago > 120:
        last_service_penalty = -250
    elif last_service_days_ago > 90:
        last_service_penalty = -100
    else:
        last_service_penalty = 0

    total_adjustment = maintenance_adjustment + recalls_penalty + last_service_penalty

    new_lower = lower_estimate + total_adjustment
    new_upper = upper_estimate + total_adjustment

    text = (
        "Service history adjustment applied. "
        f"maintenance score difference {maintenance_score_difference} -> {maintenance_adjustment}; "
        f"open recalls {open_recalls} -> {recalls_penalty}; "
        f"last service {last_service_days_ago} days ago -> {last_service_penalty}. "
        f"Total service history adjustment: {total_adjustment}."
    )
    return new_lower, new_upper, text


# -----------------------------
# Optional logging hook
# -----------------------------
def _log_evaluation_event_safe(request_data: dict[str, Any], result: dict[str, Any]) -> None:
    """
    Try several logger function names; ignore errors.
    """
    try:
        from app.backend import logger as logger_module  # type: ignore
    except Exception:
        return

    payload = {
        "event_type": "vehicle_evaluation",
        "status": "success",
        "evaluation_identifier": result.get("evaluation_identifier"),
        "request": request_data,
        "result": result,
        "logged_at_utc": _utc_now_iso(),
    }

    for fn_name in [
        "log_evaluation_event",
        "log_event",
        "write_log_event",
    ]:
        if hasattr(logger_module, fn_name):
            try:
                getattr(logger_module, fn_name)(payload)
                return
            except TypeError:
                try:
                    getattr(logger_module, fn_name)(
                        event_type="vehicle_evaluation",
                        payload=payload,
                    )
                    return
                except Exception:
                    continue
            except Exception:
                continue


# -----------------------------
# Main service entrypoint
# -----------------------------
def evaluate_vehicle(request: Any) -> dict[str, Any]:
    """
    Build a valuation result from request data and mock connectors.

    This function is intentionally tolerant of request shape to support:
    - direct script tests
    - API route calls using models
    """
    request_data = _to_dict(request)

    vin = _safe_str(request_data.get("vehicle_identification_number"))
    year = request_data.get("year")
    make = _safe_str(request_data.get("make"))
    model = _safe_str(request_data.get("model"))
    trim = _safe_str(request_data.get("trim"))
    mileage = _safe_int(request_data.get("mileage"))
    region = _safe_str(request_data.get("region"))
    condition_score = _safe_int(request_data.get("condition_score"))
    condition_notes = _safe_str(request_data.get("condition_notes"))
    estimated_preparation_cost = _safe_int(request_data.get("estimated_preparation_cost"))
    desired_sale_timeframe_days = _safe_int(request_data.get("desired_sale_timeframe_days"))

    result = empty_valuation_result()

    # IDs and timestamps
    result["evaluation_identifier"] = str(uuid4())
    result["vehicle_identification_number"] = vin
    result["created_timestamp"] = _utc_now_iso()

    # Vehicle summary
    result["vehicle_summary"]["year"] = year
    result["vehicle_summary"]["make"] = make
    result["vehicle_summary"]["model"] = model
    result["vehicle_summary"]["trim"] = trim
    result["vehicle_summary"]["mileage"] = mileage
    result["vehicle_summary"]["region"] = region
    result["vehicle_summary"]["condition_score"] = condition_score
    result["vehicle_summary"]["condition_notes"] = condition_notes

    # Start with defaults
    result["estimated_value_range"]["currency"] = "USD"
    result["estimated_value_range"]["confidence_level"] = "unknown"
    result["estimated_value_range"]["comparison_count"] = 0

    # Load comparables
    comparables = _load_matching_comparables(request_data)
    comparison_count = len(comparables)
    result["estimated_value_range"]["comparison_count"] = comparison_count

    if comparison_count <= 0:
        result["data_quality_notes"] = [
            "No matching comparable sales found for the selected year, make, model, trim, and region."
        ]
        result["recommendation"]["recommended_action"] = "manual review"
        result["explanation_for_leadership"] = (
            "No matching comparable sales were found in the current mock dataset. "
            "Please verify inputs or expand comparable matching rules."
        )
        result["analyst_summary"] = "No matching comparables found. Valuation could not be estimated."
        # Apply decision logic anyway (will return manual review)
        result = apply_decision_to_result(result)
        _log_evaluation_event_safe(request_data, result)
        return result

    # Initial min/max from comparables
    prices = [_safe_int(rec.get("sale_price")) for rec in comparables]
    prices = [p for p in prices if p is not None]
    if not prices:
        result["data_quality_notes"] = ["Matching comparables were found but sale prices are missing."]
        result["analyst_summary"] = "Comparables found but price fields were missing."
        result = apply_decision_to_result(result)
        _log_evaluation_event_safe(request_data, result)
        return result

    lower_estimate = min(prices)
    upper_estimate = max(prices)

    # Confidence (simple)
    if comparison_count >= 8:
        confidence = "medium"
    elif comparison_count >= 3:
        confidence = "medium"
    else:
        confidence = "low"
    result["estimated_value_range"]["confidence_level"] = confidence

    # Adjustments in sequence
    lower_estimate, upper_estimate, mileage_text = _apply_mileage_adjustment(
        lower_estimate=lower_estimate,
        upper_estimate=upper_estimate,
        request_mileage=mileage,
        comparables=comparables,
    )

    lower_estimate, upper_estimate, condition_text = _apply_condition_adjustment(
        lower_estimate=lower_estimate,
        upper_estimate=upper_estimate,
        condition_score=condition_score,
    )

    lower_estimate, upper_estimate, prep_text = _apply_preparation_cost_adjustment(
        lower_estimate=lower_estimate,
        upper_estimate=upper_estimate,
        estimated_preparation_cost=estimated_preparation_cost,
    )

    lower_estimate, upper_estimate, market_trend_text = _apply_market_trend_adjustment(
        lower_estimate=lower_estimate,
        upper_estimate=upper_estimate,
        desired_sale_timeframe_days=desired_sale_timeframe_days,
    )

    service_record = _load_service_history_record(vin)
    lower_estimate, upper_estimate, service_text = _apply_service_history_adjustment(
        lower_estimate=lower_estimate,
        upper_estimate=upper_estimate,
        service_record=service_record,
    )

    # Keep lower <= upper after rounding/adjustments
    if lower_estimate > upper_estimate:
        lower_estimate, upper_estimate = upper_estimate, lower_estimate

    result["estimated_value_range"]["lower_estimate"] = lower_estimate
    result["estimated_value_range"]["upper_estimate"] = upper_estimate

    result["adjustment_factors"]["mileage_impact"] = mileage_text
    result["adjustment_factors"]["condition_impact"] = condition_text
    result["adjustment_factors"]["service_history_impact"] = service_text
    result["adjustment_factors"]["preparation_cost_impact"] = prep_text
    result["adjustment_factors"]["market_trend_impact"] = market_trend_text

    result["data_quality_notes"] = [
        "Initial estimate uses matching mock comparables with simple mileage, condition, preparation cost, market trend, and service history adjustments."
    ]

    result["explanation_for_leadership"] = (
        "This initial valuation range is based on matching mock comparable sales "
        "for the same year, make, model, and region, with simple mileage, condition-score, "
        "preparation-cost, market-trend, and service-history adjustments."
    )

    result["analyst_summary"] = (
        f"Found {comparison_count} matching comparables. "
        f"Adjusted market range is {lower_estimate} to {upper_estimate}."
    )

    # Apply decision fields (sell / hold / manual review)
    result = apply_decision_to_result(result)

    # Try logging
    _log_evaluation_event_safe(request_data, result)

    return result
