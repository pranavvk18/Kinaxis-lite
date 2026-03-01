from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.demand_order import DemandOrder
from backend.schemas import DemandOrderCreate, DemandOrderRead, DemandOrderUpdate

router = APIRouter(prefix="/demand-orders", tags=["Demand Orders"])


@router.get("/", response_model=List[DemandOrderRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(DemandOrder).all()


@router.get("/{order_id}", response_model=DemandOrderRead)
def get_one(order_id: str, db: Session = Depends(get_db)):
    obj = db.query(DemandOrder).filter(DemandOrder.order_id == order_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Demand Order not found")
    return obj


@router.post("/", response_model=DemandOrderRead, status_code=201)
def create(payload: DemandOrderCreate, db: Session = Depends(get_db)):
    if db.query(DemandOrder).filter(DemandOrder.order_id == payload.order_id).first():
        raise HTTPException(status_code=400, detail="order_id already exists")
    obj = DemandOrder(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{order_id}", response_model=DemandOrderRead)
def update(order_id: str, payload: DemandOrderUpdate, db: Session = Depends(get_db)):
    obj = db.query(DemandOrder).filter(DemandOrder.order_id == order_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Demand Order not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{order_id}", status_code=204)
def delete(order_id: str, db: Session = Depends(get_db)):
    obj = db.query(DemandOrder).filter(DemandOrder.order_id == order_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Demand Order not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted, skipped = 0, 0
    for _, row in df.iterrows():
        if db.query(DemandOrder).filter(DemandOrder.order_id == row["order_id"]).first():
            skipped += 1
            continue
        obj = DemandOrder(
            order_id=row["order_id"],
            part_id=row["part_id"],
            site_id=row["site_id"],
            customer=row["customer"],
            quantity_required=float(row["quantity_required"]),
            due_date=pd.to_datetime(row["due_date"]).date(),
            status=row.get("status", "Open"),
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted, "skipped": skipped}