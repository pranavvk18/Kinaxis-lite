from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.scheduled_receipt import ScheduledReceipt
from backend.schemas import ScheduledReceiptCreate, ScheduledReceiptRead, ScheduledReceiptUpdate

router = APIRouter(prefix="/scheduled-receipts", tags=["Scheduled Receipts"])


@router.get("/", response_model=List[ScheduledReceiptRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(ScheduledReceipt).all()


@router.get("/{id}", response_model=ScheduledReceiptRead)
def get_one(id: int, db: Session = Depends(get_db)):
    obj = db.query(ScheduledReceipt).filter(ScheduledReceipt.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Scheduled Receipt not found")
    return obj


@router.post("/", response_model=ScheduledReceiptRead, status_code=201)
def create(payload: ScheduledReceiptCreate, db: Session = Depends(get_db)):
    obj = ScheduledReceipt(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{id}", response_model=ScheduledReceiptRead)
def update(id: int, payload: ScheduledReceiptUpdate, db: Session = Depends(get_db)):
    obj = db.query(ScheduledReceipt).filter(ScheduledReceipt.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Scheduled Receipt not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{id}", status_code=204)
def delete(id: int, db: Session = Depends(get_db)):
    obj = db.query(ScheduledReceipt).filter(ScheduledReceipt.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Scheduled Receipt not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted = 0
    for _, row in df.iterrows():
        obj = ScheduledReceipt(
            part_id=row["part_id"],
            supplier_id=row["supplier_id"],
            site_id=row["site_id"],
            quantity=float(row["quantity"]),
            expected_date=pd.to_datetime(row["expected_date"]).date(),
            status=row.get("status", "Pending"),
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted}