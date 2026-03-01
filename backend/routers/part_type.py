from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.part_type import PartType
from backend.schemas import PartTypeCreate, PartTypeRead, PartTypeUpdate

router = APIRouter(prefix="/part-types", tags=["Part Types"])


@router.get("/", response_model=List[PartTypeRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(PartType).all()


@router.get("/{type_id}", response_model=PartTypeRead)
def get_one(type_id: str, db: Session = Depends(get_db)):
    obj = db.query(PartType).filter(PartType.type_id == type_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part Type not found")
    return obj


@router.post("/", response_model=PartTypeRead, status_code=201)
def create(payload: PartTypeCreate, db: Session = Depends(get_db)):
    if db.query(PartType).filter(PartType.type_id == payload.type_id).first():
        raise HTTPException(status_code=400, detail="type_id already exists")
    obj = PartType(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{type_id}", response_model=PartTypeRead)
def update(type_id: str, payload: PartTypeUpdate, db: Session = Depends(get_db)):
    obj = db.query(PartType).filter(PartType.type_id == type_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part Type not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{type_id}", status_code=204)
def delete(type_id: str, db: Session = Depends(get_db)):
    obj = db.query(PartType).filter(PartType.type_id == type_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Part Type not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted, skipped = 0, 0
    for _, row in df.iterrows():
        if db.query(PartType).filter(PartType.type_id == row["type_id"]).first():
            skipped += 1
            continue
        obj = PartType(
            type_id=row["type_id"],
            type_name=row["type_name"],
            category=row.get("category", None),
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted, "skipped": skipped}