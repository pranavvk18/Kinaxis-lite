# backend/schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


# ── Part Type ──────────────────────────────────────────────
class PartTypeCreate(BaseModel):
    type_id: str
    type_name: str
    category: Optional[str] = None

class PartTypeUpdate(BaseModel):
    type_name: Optional[str] = None
    category: Optional[str] = None

class PartTypeRead(PartTypeCreate):
    class Config:
        from_attributes = True


# ── Part ───────────────────────────────────────────────────
class PartCreate(BaseModel):
    part_id: str
    name: str
    description: Optional[str] = None
    uom: str
    lead_time: int = 0
    part_type_id: str

class PartUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    uom: Optional[str] = None
    lead_time: Optional[int] = None
    part_type_id: Optional[str] = None

class PartRead(PartCreate):
    class Config:
        from_attributes = True


# ── Site ───────────────────────────────────────────────────
class SiteCreate(BaseModel):
    site_id: str
    site_name: str
    region: Optional[str] = None
    site_type: str

class SiteUpdate(BaseModel):
    site_name: Optional[str] = None
    region: Optional[str] = None
    site_type: Optional[str] = None

class SiteRead(SiteCreate):
    class Config:
        from_attributes = True


# ── Supplier ───────────────────────────────────────────────
class SupplierCreate(BaseModel):
    supplier_id: str
    name: str
    lead_time: int = 7
    reliability_score: float = 100.0
    contact_email: Optional[str] = None
    country: Optional[str] = None

class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    lead_time: Optional[int] = None
    reliability_score: Optional[float] = None
    contact_email: Optional[str] = None
    country: Optional[str] = None

class SupplierRead(SupplierCreate):
    class Config:
        from_attributes = True


# ── On Hand ────────────────────────────────────────────────
class OnHandCreate(BaseModel):
    part_id: str
    site_id: str
    quantity: float = 0.0

class OnHandUpdate(BaseModel):
    quantity: Optional[float] = None

class OnHandRead(OnHandCreate):
    id: int
    last_updated: Optional[datetime] = None
    class Config:
        from_attributes = True


# ── Scheduled Receipt ──────────────────────────────────────
class ScheduledReceiptCreate(BaseModel):
    part_id: str
    supplier_id: str
    site_id: str
    quantity: float
    expected_date: date
    status: str = "Pending"

class ScheduledReceiptUpdate(BaseModel):
    quantity: Optional[float] = None
    expected_date: Optional[date] = None
    status: Optional[str] = None

class ScheduledReceiptRead(ScheduledReceiptCreate):
    id: int
    class Config:
        from_attributes = True


# ── Demand Order ───────────────────────────────────────────
class DemandOrderCreate(BaseModel):
    order_id: str
    part_id: str
    site_id: str
    customer: str
    quantity_required: float
    due_date: date
    status: str = "Open"

class DemandOrderUpdate(BaseModel):
    customer: Optional[str] = None
    quantity_required: Optional[float] = None
    due_date: Optional[date] = None
    status: Optional[str] = None

class DemandOrderRead(DemandOrderCreate):
    class Config:
        from_attributes = True