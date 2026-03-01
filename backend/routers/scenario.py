from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from backend.database import get_db
from backend.services.scenario_engine import (
    create_scenario,
    get_all_scenarios,
    get_scenario,
    delete_scenario,
    compare_scenarios,
)

router = APIRouter(prefix="/scenarios", tags=["Scenario Planning"])


class ScenarioParams(BaseModel):
    demand_change_pct:  float = 0.0
    supply_delay_days:  int   = 0
    onhand_adjustment:  float = 0.0
    lead_time_factor:   float = 1.0


class ScenarioCreate(BaseModel):
    name:        str
    description: Optional[str] = ""
    params:      ScenarioParams


@router.get("/")
def list_scenarios(db: Session = Depends(get_db)):
    return get_all_scenarios(db)


@router.get("/compare/{scenario_id}")
def compare(
    scenario_id: str,
    vs: Optional[str] = None,
    db: Session = Depends(get_db),
):
    result = compare_scenarios(db, scenario_id_a=scenario_id, scenario_id_b=vs)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{scenario_id}")
def get_one(scenario_id: str, db: Session = Depends(get_db)):
    scenario = get_scenario(db, scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario


@router.post("/", status_code=201)
def create(payload: ScenarioCreate, db: Session = Depends(get_db)):
    return create_scenario(
        db=db,
        name=payload.name,
        description=payload.description,
        params=payload.params.model_dump(),
    )


@router.delete("/{scenario_id}", status_code=204)
def delete(scenario_id: str, db: Session = Depends(get_db)):
    if not delete_scenario(db, scenario_id):
        raise HTTPException(status_code=404, detail="Scenario not found")