from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.services.balancing_engine import run_balancing_engine

router = APIRouter(prefix="/balancing", tags=["Supply vs Demand Balancing"])


@router.get("/run")
def run_balancing(db: Session = Depends(get_db)):
    """
    Runs the supply vs demand balancing engine.
    Returns exceptions list, part balances, and summary KPIs.
    """
    return run_balancing_engine(db)


@router.get("/exceptions")
def get_exceptions(db: Session = Depends(get_db)):
    """Returns only the exceptions list (shortages, excess, late receipts, unconfirmed)."""
    result = run_balancing_engine(db)
    return {"exceptions": result["exceptions"], "summary": result["summary"]}


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    """Returns only the KPI summary counts."""
    result = run_balancing_engine(db)
    return result["summary"]