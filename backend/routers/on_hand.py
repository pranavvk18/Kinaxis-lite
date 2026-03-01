from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.on_hand import OnHand
from backend.schemas import OnHandCreate, OnHandRead, OnHandUpdate

router = APIRouter(prefix="/on-hand", tags=["On Hand"])


@router.get("/", response_model=List[OnHandRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(OnHand).all()


@router.get("/{id}", response_model=OnHandRead)
def get_one(id: int, db: Session = Depends(get_db)):
    obj = db.query(OnHand).filter(OnHand.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="On Hand record not found")
    return obj


@router.post("/", response_model=OnHandRead, status_code=201)
def create(payload: OnHandCreate, db: Session = Depends(get_db)):
    obj = OnHand(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{id}", response_model=OnHandRead)
def update(id: int, payload: OnHandUpdate, db: Session = Depends(get_db)):
    obj = db.query(OnHand).filter(OnHand.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="On Hand record not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{id}", status_code=204)
def delete(id: int, db: Session = Depends(get_db)):
    obj = db.query(OnHand).filter(OnHand.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="On Hand record not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted = 0
    for _, row in df.iterrows():
        obj = OnHand(
            part_id=row["part_id"],
            site_id=row["site_id"],
            quantity=float(row["quantity"]),
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted}