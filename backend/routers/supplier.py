from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.supplier import Supplier
from backend.schemas import SupplierCreate, SupplierRead, SupplierUpdate

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.get("/", response_model=List[SupplierRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(Supplier).all()


@router.get("/{supplier_id}", response_model=SupplierRead)
def get_one(supplier_id: str, db: Session = Depends(get_db)):
    obj = db.query(Supplier).filter(Supplier.supplier_id == supplier_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return obj


@router.post("/", response_model=SupplierRead, status_code=201)
def create(payload: SupplierCreate, db: Session = Depends(get_db)):
    if db.query(Supplier).filter(Supplier.supplier_id == payload.supplier_id).first():
        raise HTTPException(status_code=400, detail="supplier_id already exists")
    obj = Supplier(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{supplier_id}", response_model=SupplierRead)
def update(supplier_id: str, payload: SupplierUpdate, db: Session = Depends(get_db)):
    obj = db.query(Supplier).filter(Supplier.supplier_id == supplier_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Supplier not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{supplier_id}", status_code=204)
def delete(supplier_id: str, db: Session = Depends(get_db)):
    obj = db.query(Supplier).filter(Supplier.supplier_id == supplier_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Supplier not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted, skipped = 0, 0
    for _, row in df.iterrows():
        if db.query(Supplier).filter(Supplier.supplier_id == row["supplier_id"]).first():
            skipped += 1
            continue
        obj = Supplier(
            supplier_id=row["supplier_id"],
            name=row["name"],
            lead_time=int(row.get("lead_time", 7)),
            reliability_score=float(row.get("reliability_score", 100.0)),
            contact_email=row.get("contact_email", None),
            country=row.get("country", None),
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted, "skipped": skipped}