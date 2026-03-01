from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from backend.database import get_db
from backend.models.site import Site
from backend.schemas import SiteCreate, SiteRead, SiteUpdate

router = APIRouter(prefix="/sites", tags=["Sites"])


@router.get("/", response_model=List[SiteRead])
def get_all(db: Session = Depends(get_db)):
    return db.query(Site).all()


@router.get("/{site_id}", response_model=SiteRead)
def get_one(site_id: str, db: Session = Depends(get_db)):
    obj = db.query(Site).filter(Site.site_id == site_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Site not found")
    return obj


@router.post("/", response_model=SiteRead, status_code=201)
def create(payload: SiteCreate, db: Session = Depends(get_db)):
    if db.query(Site).filter(Site.site_id == payload.site_id).first():
        raise HTTPException(status_code=400, detail="site_id already exists")
    obj = Site(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{site_id}", response_model=SiteRead)
def update(site_id: str, payload: SiteUpdate, db: Session = Depends(get_db)):
    obj = db.query(Site).filter(Site.site_id == site_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Site not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{site_id}", status_code=204)
def delete(site_id: str, db: Session = Depends(get_db)):
    obj = db.query(Site).filter(Site.site_id == site_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Site not found")
    db.delete(obj)
    db.commit()


@router.post("/upload-csv/", status_code=201)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = pd.read_csv(io.BytesIO(contents))
    inserted, skipped = 0, 0
    for _, row in df.iterrows():
        if db.query(Site).filter(Site.site_id == row["site_id"]).first():
            skipped += 1
            continue
        obj = Site(
            site_id=row["site_id"],
            site_name=row["site_name"],
            region=row.get("region", None),
            site_type=row["site_type"],
        )
        db.add(obj)
        inserted += 1
    db.commit()
    return {"inserted": inserted, "skipped": skipped}