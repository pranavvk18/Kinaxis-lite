"""
Demand Forecasting Engine
Uses historical Demand Orders from the DB to forecast future demand per part.

Approach:
  - Aggregates historical demand orders by week per part
  - Computes forecast using Weighted Moving Average + Linear Trend
  - Returns actuals, forecast, and upper/lower confidence bounds
  - Also supports manual override storage in memory (can be moved to DB later)
"""

from sqlalchemy.orm import Session
from backend.models.demand_order import DemandOrder
from backend.models.part import Part
from datetime import date, timedelta
import pandas as pd
import numpy as np


# In-memory override store: { part_id: { "week_label": override_qty } }
_manual_overrides: dict = {}


def get_weekly_actuals(db: Session, part_id: str) -> pd.DataFrame:
    """
    Pulls all demand orders for a part and aggregates by week (Monday-snapped).
    Returns a DataFrame with columns: [ds (week start date), y (total demand)]
    """
    orders = db.query(DemandOrder).filter(
        DemandOrder.part_id == part_id,
    ).all()

    if not orders:
        return pd.DataFrame(columns=["ds", "y"])

    records = [{"ds": o.due_date, "y": o.quantity_required} for o in orders]
    df = pd.DataFrame(records)
    df["ds"] = pd.to_datetime(df["ds"])

    # Snap each date to the Monday of its week
    df["ds"] = df["ds"] - pd.to_timedelta(df["ds"].dt.dayofweek, unit="D")
    weekly = df.groupby("ds")["y"].sum().reset_index().sort_values("ds")
    return weekly


def weighted_moving_average(values: list, weights: list = None) -> float:
    """Compute weighted moving average. More recent values get higher weight."""
    n = len(values)
    if n == 0:
        return 0.0
    if weights is None:
        weights = list(range(1, n + 1))  # linear weights: older = lower
    weights = weights[-n:]
    total_weight = sum(weights)
    return sum(v * w for v, w in zip(values, weights)) / total_weight


def compute_trend(values: list) -> float:
    """
    Computes average week-over-week change (trend slope).
    Returns positive for growing demand, negative for declining.
    Returns 0 if only one data point.
    """
    if len(values) < 2:
        return 0.0
    diffs = [values[i] - values[i - 1] for i in range(1, len(values))]
    return float(np.mean(diffs))


def run_forecast(db: Session, part_id: str, forecast_weeks: int = 8) -> dict:
    """
    Main forecasting function.

    Returns:
      - part_id, part_name
      - actuals: list of { week, quantity }
      - forecast: list of { week, forecast, lower_bound, upper_bound }
      - overrides: any manually set values
      - summary stats
    """
    part = db.query(Part).filter(Part.part_id == part_id).first()
    part_name = part.name if part else part_id

    actuals_df = get_weekly_actuals(db, part_id)

    # ── No data at all ────────────────────────────────────────────────────
    if len(actuals_df) == 0:
        return {
            "part_id": part_id,
            "part_name": part_name,
            "actuals": [],
            "forecast": [],
            "overrides": {},
            "error": "No demand orders found for this part.",
            "summary": {},
        }

    # ── Build actuals list ────────────────────────────────────────────────
    actuals_list = [
        {"week": row["ds"].strftime("%d %b %Y"), "quantity": round(row["y"], 2)}
        for _, row in actuals_df.iterrows()
    ]

    values = actuals_df["y"].tolist()
    last_date = actuals_df["ds"].max()

    # ── Compute base forecast ─────────────────────────────────────────────
    # Works with even 1 data point — trend will just be 0
    window = min(6, len(values))
    trend = compute_trend(values[-window:])
    base_forecast = weighted_moving_average(values[-window:])

    # Std dev for confidence bounds — use % of base if only 1 point
    if len(values) >= 2:
        std_dev = float(np.std(values[-window:]))
    else:
        std_dev = base_forecast * 0.10   # fallback: 10% of base

    # ── Build forecast weeks ──────────────────────────────────────────────
    forecast_list = []
    overrides = _manual_overrides.get(part_id, {})

    for i in range(1, forecast_weeks + 1):
        forecast_week_date = last_date + timedelta(weeks=i)
        week_label = forecast_week_date.strftime("%d %b %Y")

        # Trend contribution decays over time
        trend_contribution = trend * i * max(0, 1 - i * 0.1)
        raw_forecast = max(0.0, base_forecast + trend_contribution)

        # Confidence bounds widen further into the future
        spread = std_dev * (1 + i * 0.15)
        lower = round(max(0.0, raw_forecast - spread), 2)
        upper = round(raw_forecast + spread, 2)
        forecast_qty = round(raw_forecast, 2)

        # Apply manual override if set for this week
        final_qty = overrides.get(week_label, forecast_qty)

        forecast_list.append({
            "week": week_label,
            "forecast": forecast_qty,
            "adjusted_forecast": round(final_qty, 2),
            "lower_bound": lower,
            "upper_bound": upper,
            "is_override": week_label in overrides,
        })

    # ── Summary stats ─────────────────────────────────────────────────────
    avg_actual   = round(float(np.mean(values)), 2)
    avg_forecast = round(float(np.mean([f["forecast"] for f in forecast_list])), 2)

    if len(values) < 2:
        trend_label = "➡️ Stable (limited data)"
    elif trend > 1:
        trend_label = "📈 Growing"
    elif trend < -1:
        trend_label = "📉 Declining"
    else:
        trend_label = "➡️ Stable"

    return {
        "part_id": part_id,
        "part_name": part_name,
        "actuals": actuals_list,
        "forecast": forecast_list,
        "overrides": overrides,
        "summary": {
            "total_historical_weeks": len(actuals_list),
            "avg_weekly_actual_demand": avg_actual,
            "avg_weekly_forecast": avg_forecast,
            "trend_direction": trend_label,
            "trend_slope": round(trend, 2),
            "forecast_weeks": forecast_weeks,
        },
    }


def set_manual_override(part_id: str, week_label: str, quantity: float):
    """Store a manual override for a specific part + week."""
    if part_id not in _manual_overrides:
        _manual_overrides[part_id] = {}
    _manual_overrides[part_id][week_label] = quantity


def clear_overrides(part_id: str):
    """Clear all manual overrides for a part."""
    if part_id in _manual_overrides:
        del _manual_overrides[part_id]


def get_all_parts_forecast_summary(db: Session, forecast_weeks: int = 4) -> list:
    """
    Returns a lightweight forecast summary for all parts.
    Used on the all-parts summary table at the bottom of the forecasting page.
    """
    parts = db.query(Part).all()
    summaries = []
    for part in parts:
        result = run_forecast(db, part.part_id, forecast_weeks=forecast_weeks)
        summaries.append({
            "part_id": part.part_id,
            "part_name": part.name,
            "avg_weekly_demand": result["summary"].get("avg_weekly_actual_demand", 0),
            "avg_weekly_forecast": result["summary"].get("avg_weekly_forecast", 0),
            "trend": result["summary"].get("trend_direction", "N/A"),
            "data_available": len(result.get("actuals", [])) >= 2,
        })
    return summaries