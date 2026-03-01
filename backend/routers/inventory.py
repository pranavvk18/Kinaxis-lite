from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.services.inventory_service import compute_inventory_position

router = APIRouter(prefix="/inventory", tags=["Inventory Position"])


@router.get("/position")
def get_inventory_position(
    num_weeks: int = Query(default=8, ge=1, le=26),
    db: Session = Depends(get_db),
):
    """
    Returns time-phased projected inventory position per part per site.
    num_weeks: how many weeks ahead to project (1-26, default 8)
    """
    results = compute_inventory_position(db, num_weeks=num_weeks)
    return {"data": results, "num_weeks": num_weeks}


@router.get("/position/shortages")
def get_shortages_only(
    num_weeks: int = Query(default=8, ge=1, le=26),
    db: Session = Depends(get_db),
):
    """Returns only part/site combinations that have at least one week with negative projected stock."""
    results = compute_inventory_position(db, num_weeks=num_weeks)
    shortages = [r for r in results if r["has_shortage"]]
    return {"data": shortages, "count": len(shortages)}