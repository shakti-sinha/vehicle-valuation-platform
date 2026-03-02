"""
Decision helper for vehicle valuation results.

This reads a saved valuation result JSON file and prints:
- Sell
- Hold
- Manual Review

No changes needed to the main app.
"""

import json
import re
import sys
from pathlib import Path


def parse_market_trend_decrease_percent(trend_text: str) -> float:
    """
    Extract market trend decrease percent from text like:
    'Applied market trend decrease: 1.00%.'
    """
    if not trend_text:
        return 0.0

    match = re.search(r"Applied market trend decrease:\s*([0-9.]+)%", trend_text)
    if match:
        return float(match.group(1))
    return 0.0


def decide_sell_or_hold(data: dict) -> tuple[str, str]:
    """
    Simple rule-based decision:
    - Manual Review if no comparables or low/unknown confidence
    - Sell if trend decrease > 0 and confidence is usable
    - Hold otherwise
    """
    estimated_value_range = data.get("estimated_value_range", {})
    adjustment_factors = data.get("adjustment_factors", {})

    comparison_count = estimated_value_range.get("comparison_count", 0)
    confidence_level = str(estimated_value_range.get("confidence_level", "unknown")).lower()
    market_trend_text = adjustment_factors.get("market_trend_impact", "")
    market_trend_decrease_percent = parse_market_trend_decrease_percent(market_trend_text)

    if comparison_count <= 0:
        return (
            "Manual Review",
            "No matching comparable sales were found, so the decision cannot be made reliably.",
        )

    if confidence_level in {"low", "unknown"}:
        return (
            "Manual Review",
            "Confidence is low or unknown, so a person should review before deciding.",
        )

    if market_trend_decrease_percent > 0:
        return (
            "Sell",
            "A short-term market decline is expected, so waiting may reduce value.",
        )

    return (
        "Hold",
        "No short-term negative market trend was applied, so holding and re-checking is reasonable.",
    )


def main() -> None:
    # default file name if not provided
    file_name = sys.argv[1] if len(sys.argv) > 1 else "result.json"
    file_path = Path(file_name)

    if not file_path.exists():
        print(f"Error: file not found -> {file_path}")
        print("Tip: save your valuation response as result.json and run again.")
        return

    with file_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    decision, reason = decide_sell_or_hold(data)

    estimated_value_range = data.get("estimated_value_range", {})
    comparison_count = estimated_value_range.get("comparison_count", 0)
    confidence_level = estimated_value_range.get("confidence_level", "unknown")
    trend_text = data.get("adjustment_factors", {}).get("market_trend_impact", "")
    trend_percent = parse_market_trend_decrease_percent(trend_text)

    print("\n=== Decision Helper Result ===")
    print(f"Decision: {decision}")
    print(f"Reason: {reason}")
    print("\n--- Inputs used for decision ---")
    print(f"Comparable count: {comparison_count}")
    print(f"Confidence level: {confidence_level}")
    print(f"Market trend decrease (%): {trend_percent}")
    print("==============================\n")


if __name__ == "__main__":
    main()
