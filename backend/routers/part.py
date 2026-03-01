from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.part import Part
from backend.schemas import PartCreate, PartRead, PartUpdate

router = APIRouter(prefix="/parts", tags=["Parts"])


@router.get("/", response_model=List[PartRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(Part).all()


@router.get("/{part_id}", response_model=PartRead)
def get_one(part_id: str, db: Session = Depends(get_db)):
    obj = db.query(Part).filter(Part.part_id == part_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part not found")
    return obj


@router.post("/", response_model=PartRead, status_code=201)
def create(payload: PartCreate, db: Session = Depends(get_db)):
    if db.query(Part).filter(Part.part_id == payload.part_id).first():
        raise HTTPException(status_code=400, detail="part_id already exists")
    obj = Part(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{part_id}", response_model=PartRead)
def update(part_id: str, payload: PartUpdate, db: Session = Depends(get_db)):
    obj = db.query(Part).filter(Part.part_id == part_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{part_id}", status_code=204)
def delete(part_id: str, db: Session = Depends(get_db)):
    obj = db.query(Part).filter(Part.part_id == part_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted, skipped = 0, 0
    for _, row in df.iterrows():
        if db.query(Part).filter(Part.part_id == row["part_id"]).first():
            skipped += 1
            continue
        obj = Part(
            part_id=row["part_id"],
            name=row["name"],
            description=row.get("description", None),
            uom=row["uom"],
            lead_time=int(row.get("lead_time", 0)),
            part_type_id=row["part_type_id"],
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted, "skipped": skipped}