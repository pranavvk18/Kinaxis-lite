from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database import get_db
from backend.services.forecast_engine import (
    run_forecast,
    set_manual_override,
    clear_overrides,
    get_all_parts_forecast_summary,
)

router = APIRouter(prefix="/forecasting", tags=["Demand Forecasting"])


class OverridePayload(BaseModel):
    part_id: str
    week_label: str
    quantity: float


@router.get("/run/{part_id}")
def forecast_part(
    part_id: str,
    forecast_weeks: int = Query(default=8, ge=1, le=26),
    db: Session = Depends(get_db),
):
    """
    Run demand forecast for a specific part.
    Returns actuals, forecast values, confidence bounds, and summary stats.
    Only raises 400 if there are zero demand orders — single data points are handled gracefully.
    """
    result = run_forecast(db, part_id, forecast_weeks=forecast_weeks)

    # Only hard-fail if no orders at all
    if result.get("error") and len(result.get("actuals", [])) == 0 and len(result.get("forecast", [])) == 0:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@router.get("/summary")
def forecast_summary(
    forecast_weeks: int = Query(default=4, ge=1, le=12),
    db: Session = Depends(get_db),
):
    """Returns a lightweight forecast summary for all parts."""
    return get_all_parts_forecast_summary(db, forecast_weeks=forecast_weeks)


@router.post("/override")
def add_override(payload: OverridePayload):
    """Set a manual override for a specific part + forecast week."""
    set_manual_override(payload.part_id, payload.week_label, payload.quantity)
    return {"message": f"Override set for {payload.part_id} on {payload.week_label} = {payload.quantity}"}


@router.delete("/override/{part_id}")
def remove_overrides(part_id: str):
    """Clear all manual overrides for a part."""
    clear_overrides(part_id)
    return {"message": f"All overrides cleared for {part_id}"}