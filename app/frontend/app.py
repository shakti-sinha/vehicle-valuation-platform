"""
Simple Streamlit front-end for the vehicle valuation platform.

This version:
- checks backend health
- submits a vehicle valuation request to the backend
- displays valuation result sections
- shows decision (sell / hold / manual review) clearly
"""

import requests
import streamlit as st

BACKEND_BASE_URL = "http://127.0.0.1:8000"


def safe_get(d, *keys, default="N/A"):
    current = d
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    if current is None:
        return default
    return current


st.set_page_config(page_title="Vehicle Valuation Platform", layout="wide")

st.title("Vehicle Valuation Platform")
st.caption("Local prototype front-end for valuation workflow")

# -----------------------------
# Sidebar / demo presets
# -----------------------------
st.sidebar.header("Demo Inputs")

preset = st.sidebar.selectbox(
    "Choose demo vehicle",
    [
        "Ford Transit Cargo Van 2022 (Ontario)",
        "Ford Transit Cargo Van 2021 (Ontario)",
        "Ford Transit Passenger Van 2022 (Ontario)",
        "Ford F-150 XLT 2022 (Ontario)",
        "Chevrolet Express Cargo Van 2021 (Ontario)",
        "Custom",
    ],
)

preset_values = {
    "Ford Transit Cargo Van 2022 (Ontario)": {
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
        "requested_by": "streamlit_demo_user",
    },
    "Ford Transit Cargo Van 2021 (Ontario)": {
        "vehicle_identification_number": "1FTYE1Y89NWX22222",
        "year": 2021,
        "make": "Ford",
        "model": "Transit",
        "trim": "Cargo Van",
        "mileage": 91000,
        "region": "Ontario",
        "condition_score": 6,
        "condition_notes": "Moderate wear from fleet use.",
        "estimated_preparation_cost": 1200,
        "desired_sale_timeframe_days": 15,
        "requested_by": "streamlit_demo_user",
    },
    "Ford Transit Passenger Van 2022 (Ontario)": {
        "vehicle_identification_number": "1FTBR1C8XNKA33333",
        "year": 2022,
        "make": "Ford",
        "model": "Transit",
        "trim": "Passenger Van",
        "mileage": 74000,
        "region": "Ontario",
        "condition_score": 8,
        "condition_notes": "Clean cabin, light exterior wear.",
        "estimated_preparation_cost": 600,
        "desired_sale_timeframe_days": 10,
        "requested_by": "streamlit_demo_user",
    },
    "Ford F-150 XLT 2022 (Ontario)": {
        "vehicle_identification_number": "1FTEW1EPXNFA44444",
        "year": 2022,
        "make": "Ford",
        "model": "F-150",
        "trim": "XLT",
        "mileage": 58000,
        "region": "Ontario",
        "condition_score": 8,
        "condition_notes": "Good condition, minor scratches.",
        "estimated_preparation_cost": 500,
        "desired_sale_timeframe_days": 12,
        "requested_by": "streamlit_demo_user",
    },
    "Chevrolet Express Cargo Van 2021 (Ontario)": {
        "vehicle_identification_number": "1GCWGAFP5M1555555",
        "year": 2021,
        "make": "Chevrolet",
        "model": "Express",
        "trim": "Cargo Van",
        "mileage": 93000,
        "region": "Ontario",
        "condition_score": 5,
        "condition_notes": "Fleet wear and interior usage marks.",
        "estimated_preparation_cost": 1400,
        "desired_sale_timeframe_days": 18,
        "requested_by": "streamlit_demo_user",
    },
}

selected_data = preset_values.get(preset, {})

# -----------------------------
# Backend health check
# -----------------------------
with st.expander("Backend connection check", expanded=False):
    if st.button("Check Backend Health"):
        try:
            response = requests.get(f"{BACKEND_BASE_URL}/health", timeout=5)
            response.raise_for_status()
            st.success("Backend is reachable.")
            st.json(response.json())
        except requests.RequestException as error:
            st.error("Could not reach backend.")
            st.exception(error)

# -----------------------------
# Input form
# -----------------------------
st.subheader("Vehicle Valuation Request")

with st.form("valuation_form"):
    col1, col2 = st.columns(2)

    with col1:
        vehicle_identification_number = st.text_input(
            "Vehicle Identification Number",
            value=selected_data.get("vehicle_identification_number", ""),
        )
        year = st.number_input(
            "Year",
            min_value=2000,
            max_value=2035,
            value=int(selected_data.get("year", 2022)),
            step=1,
        )
        make = st.text_input("Make", value=selected_data.get("make", "Ford"))
        model = st.text_input("Model", value=selected_data.get("model", "Transit"))
        trim = st.text_input("Trim", value=selected_data.get("trim", "Cargo Van"))
        region = st.text_input("Region", value=selected_data.get("region", "Ontario"))

    with col2:
        mileage = st.number_input(
            "Mileage",
            min_value=0,
            max_value=500000,
            value=int(selected_data.get("mileage", 78000)),
            step=100,
        )
        condition_score = st.number_input(
            "Condition Score (1-10)",
            min_value=1,
            max_value=10,
            value=int(selected_data.get("condition_score", 7)),
            step=1,
        )
        estimated_preparation_cost = st.number_input(
            "Estimated Preparation Cost",
            min_value=0,
            max_value=20000,
            value=int(selected_data.get("estimated_preparation_cost", 850)),
            step=50,
        )
        desired_sale_timeframe_days = st.number_input(
            "Desired Sale Timeframe (days)",
            min_value=0,
            max_value=365,
            value=int(selected_data.get("desired_sale_timeframe_days", 20)),
            step=1,
        )
        requested_by = st.text_input(
            "Requested By",
            value=selected_data.get("requested_by", "streamlit_demo_user"),
        )

    condition_notes = st.text_area(
        "Condition Notes",
        value=selected_data.get("condition_notes", "Minor body wear and tire wear."),
        height=80,
    )

    submitted = st.form_submit_button("Evaluate Vehicle")

# -----------------------------
# Submit to backend
# -----------------------------
if submitted:
    payload = {
        "vehicle_identification_number": vehicle_identification_number.strip(),
        "year": int(year),
        "make": make.strip(),
        "model": model.strip(),
        "trim": trim.strip(),
        "mileage": int(mileage),
        "region": region.strip(),
        "condition_score": int(condition_score),
        "condition_notes": condition_notes.strip(),
        "estimated_preparation_cost": int(estimated_preparation_cost),
        "desired_sale_timeframe_days": int(desired_sale_timeframe_days),
        "requested_by": requested_by.strip() or "streamlit_demo_user",
    }

    with st.spinner("Evaluating vehicle..."):
        try:
            response = requests.post(
                f"{BACKEND_BASE_URL}/evaluate",
                json=payload,
                timeout=20,
            )

            if response.status_code >= 400:
                st.error(f"Backend returned an error (status {response.status_code})")
                try:
                    st.json(response.json())
                except Exception:
                    st.text(response.text)
            else:
                result = response.json()
                st.success("Evaluation completed.")

                # -----------------------------
                # Top summary / decision
                # -----------------------------
                recommendation = result.get("recommendation", {})
                estimated_value_range = result.get("estimated_value_range", {})

                st.subheader("Decision")
                dcol1, dcol2, dcol3 = st.columns(3)

                with dcol1:
                    decision_value = str(recommendation.get("decision", "not available")).title()
                    st.metric("Decision", decision_value)

                with dcol2:
                    lower_estimate = estimated_value_range.get("lower_estimate")
                    upper_estimate = estimated_value_range.get("upper_estimate")
                    if lower_estimate is not None and upper_estimate is not None:
                        st.metric("Estimated Value Range", f"{lower_estimate} - {upper_estimate}")
                    else:
                        st.metric("Estimated Value Range", "N/A")

                with dcol3:
                    st.metric(
                        "Confidence",
                        str(estimated_value_range.get("confidence_level", "unknown")).title(),
                    )

                st.write(f"**Decision Reason:** {recommendation.get('decision_reason', 'not available')}")
                st.write(f"**Timing:** {recommendation.get('timing', 'not available')}")
                st.write(f"**Recommended Action:** {recommendation.get('recommended_action', 'not available')}")

                # -----------------------------
                # Main result sections
                # -----------------------------
                st.subheader("Main Result Sections")

                vehicle_summary = result.get("vehicle_summary", {})
                vcol1, vcol2 = st.columns(2)

                with vcol1:
                    st.markdown("### Vehicle Summary")
                    st.write(f"**Vehicle Identification Number:** {result.get('vehicle_identification_number', 'N/A')}")
                    st.write(f"**Year:** {vehicle_summary.get('year', 'N/A')}")
                    st.write(f"**Make:** {vehicle_summary.get('make', 'N/A')}")
                    st.write(f"**Model:** {vehicle_summary.get('model', 'N/A')}")
                    st.write(f"**Trim:** {vehicle_summary.get('trim', 'N/A')}")
                    st.write(f"**Mileage:** {vehicle_summary.get('mileage', 'N/A')}")
                    st.write(f"**Region:** {vehicle_summary.get('region', 'N/A')}")

                with vcol2:
                    st.markdown("### Valuation Summary")
                    st.write(f"**Lower Estimate:** {estimated_value_range.get('lower_estimate', 'N/A')}")
                    st.write(f"**Upper Estimate:** {estimated_value_range.get('upper_estimate', 'N/A')}")
                    st.write(f"**Currency:** {estimated_value_range.get('currency', 'N/A')}")
                    st.write(f"**Comparable Count:** {estimated_value_range.get('comparison_count', 'N/A')}")

                # -----------------------------
                # Recommendation details
                # -----------------------------
                st.subheader("Recommendation Details")
                rcol1, rcol2 = st.columns(2)
                with rcol1:
                    st.write(f"**Primary Sales Channel:** {recommendation.get('primary_sales_channel', 'not available')}")
                    st.write(f"**Backup Sales Channel:** {recommendation.get('backup_sales_channel', 'not available')}")
                with rcol2:
                    st.write(f"**Recommended Action:** {recommendation.get('recommended_action', 'not available')}")
                    st.write(f"**Timing:** {recommendation.get('timing', 'not available')}")

                # -----------------------------
                # Adjustment details
                # -----------------------------
                st.subheader("Adjustment Details")
                adjustments = result.get("adjustment_factors", {})
                st.write(f"**Mileage Impact:** {adjustments.get('mileage_impact', 'N/A')}")
                st.write(f"**Condition Impact:** {adjustments.get('condition_impact', 'N/A')}")
                st.write(f"**Service History Impact:** {adjustments.get('service_history_impact', 'N/A')}")
                st.write(f"**Preparation Cost Impact:** {adjustments.get('preparation_cost_impact', 'N/A')}")
                st.write(f"**Market Trend Impact:** {adjustments.get('market_trend_impact', 'N/A')}")

                # -----------------------------
                # Explanations
                # -----------------------------
                st.subheader("Analyst Summary")
                st.write(result.get("analyst_summary", "N/A"))

                st.subheader("Leadership Explanation")
                st.write(result.get("explanation_for_leadership", "N/A"))

                # -----------------------------
                # Data quality / risks
                # -----------------------------
                st.subheader("Data Quality Notes")
                data_quality_notes = result.get("data_quality_notes", [])
                if data_quality_notes:
                    for note in data_quality_notes:
                        st.write(f"- {note}")
                else:
                    st.write("N/A")

                st.subheader("Risk Notes")
                risk_notes = result.get("risk_notes", [])
                if risk_notes:
                    for note in risk_notes:
                        st.write(f"- {note}")
                else:
                    st.write("N/A")

                # -----------------------------
                # Raw response (debug)
                # -----------------------------
                with st.expander("Raw JSON Response", expanded=False):
                    st.json(result)

        except requests.RequestException as error:
            st.error("Could not reach backend evaluate endpoint.")
            st.exception(error)
