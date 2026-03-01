from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class ScheduledReceipt(Base):
    __tablename__ = "scheduled_receipt"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    part_id       = Column(String, ForeignKey("part.part_id"), nullable=False)
    supplier_id   = Column(String, ForeignKey("supplier.supplier_id"), nullable=False)
    site_id       = Column(String, ForeignKey("site.site_id"), nullable=False)
    quantity      = Column(Float, nullable=False)
    expected_date = Column(Date, nullable=False)
    status        = Column(String, default="Pending")   # Confirmed, Pending, Late, Cancelled

    part     = relationship("Part", back_populates="scheduled_receipts")
    supplier = relationship("Supplier", back_populates="scheduled_receipts")
    site     = relationship("Site", back_populates="scheduled_receipts")