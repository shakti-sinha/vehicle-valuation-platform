"""
Decision logic for vehicle valuation results.

This module adds a simple rule-based decision layer on top of the valuation output.

Decision values:
- sell
- hold
- manual review

Why this exists:
The valuation engine estimates a value range, but business users also need
a simple action suggestion. This module provides a transparent first version.
"""

import re
from typing import Any, Dict, Tuple


def _parse_market_trend_decrease_percent(market_trend_impact_text: str) -> float:
    """
    Extract the market trend decrease percent from text like:
    'Applied market trend decrease: 1.00%.'

    Returns 0.0 if not found.
    """
    if not market_trend_impact_text:
        return 0.0

    match = re.search(
        r"Applied market trend decrease:\s*([0-9]+(?:\.[0-9]+)?)%",
        market_trend_impact_text,
    )
    if not match:
        return 0.0

    try:
        return float(match.group(1))
    except ValueError:
        return 0.0


def decide_from_result(result: Dict[str, Any]) -> Tuple[str, str, str]:
    """
    Read the current valuation result and return:
    (decision, timing, decision_reason)

    Rules (simple demo version):
    1) Manual review if no comparables
    2) Manual review if confidence is low or unknown
    3) Sell if market trend decrease > 0
    4) Hold otherwise
    """
    estimated_value_range = result.get("estimated_value_range", {})
    adjustment_factors = result.get("adjustment_factors", {})
    recommendation = result.get("recommendation", {})

    comparison_count = estimated_value_range.get("comparison_count", 0)
    confidence_level = str(
        estimated_value_range.get("confidence_level", "unknown")
    ).strip().lower()

    market_trend_impact_text = str(
        adjustment_factors.get("market_trend_impact", "")
    )
    market_trend_decrease_percent = _parse_market_trend_decrease_percent(
        market_trend_impact_text
    )

    # Try to read desired sale timeframe from text if present (optional)
    # Example text:
    # "Desired sale timeframe: 20 days (capped at 20 days for this version)..."
    timing_days_match = re.search(
        r"Desired sale timeframe:\s*([0-9]+)\s*days",
        market_trend_impact_text,
    )
    desired_days = None
    if timing_days_match:
        try:
            desired_days = int(timing_days_match.group(1))
        except ValueError:
            desired_days = None

    if comparison_count <= 0:
        return (
            "manual review",
            "not available",
            "No matching comparable sales were found, so the tool cannot make a reliable sell-or-hold decision.",
        )

    if confidence_level in {"low", "unknown"}:
        return (
            "manual review",
            "review within 1-2 business days",
            "The estimate confidence is limited, so manual review is recommended before deciding to sell or hold.",
        )

    if market_trend_decrease_percent > 0:
        if desired_days is None:
            desired_days = 14
        # Keep timing reasonable for this version
        desired_days = min(max(desired_days, 1), 30)

        return (
            "sell",
            f"sell within {desired_days} days",
            "A short-term market decline was applied, so waiting may reduce value. Selling sooner is recommended.",
        )

    return (
        "hold",
        "re-evaluate in 7-14 days",
        "No short-term negative market trend signal was applied, so a short hold and re-evaluation is reasonable.",
    )


def apply_decision_to_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mutate and return the valuation result by adding decision fields under recommendation.

    Added/updated keys:
    - recommendation.decision
    - recommendation.decision_reason
    - recommendation.timing
    - recommendation.recommended_action
    - recommendation.primary_sales_channel
    - recommendation.backup_sales_channel
    """
    if "recommendation" not in result or not isinstance(result["recommendation"], dict):
        result["recommendation"] = {}

    decision, timing, reason = decide_from_result(result)

    result["recommendation"]["decision"] = decision
    result["recommendation"]["decision_reason"] = reason
    result["recommendation"]["timing"] = timing

    if decision == "sell":
        result["recommendation"]["recommended_action"] = "sell now"
        result["recommendation"]["primary_sales_channel"] = "dealer direct (placeholder)"
        result["recommendation"]["backup_sales_channel"] = "online auction (placeholder)"
    elif decision == "hold":
        result["recommendation"]["recommended_action"] = "hold and re-evaluate"
        result["recommendation"]["primary_sales_channel"] = "not applicable yet"
        result["recommendation"]["backup_sales_channel"] = "not applicable yet"
    else:
        result["recommendation"]["recommended_action"] = "manual review"
        result["recommendation"]["primary_sales_channel"] = "manual review"
        result["recommendation"]["backup_sales_channel"] = "manual review"

    # Optional: append decision explanation into leadership explanation (keeps it visible in UI)
    existing_explanation = str(result.get("explanation_for_leadership", "")).strip()
    decision_sentence = f" Decision suggestion: {reason}"

    if existing_explanation:
        if decision_sentence.strip() not in existing_explanation:
            result["explanation_for_leadership"] = existing_explanation + decision_sentence
    else:
        result["explanation_for_leadership"] = reason

    return result
