from sqlalchemy import Column, String, Integer, Float
from sqlalchemy.orm import relationship
from backend.database import Base


class Supplier(Base):
    __tablename__ = "supplier"

    supplier_id       = Column(String, primary_key=True, index=True)
    name              = Column(String, nullable=False)
    lead_time         = Column(Integer, default=7)          # days
    reliability_score = Column(Float, default=100.0)        # 0-100%
    contact_email     = Column(String, nullable=True)
    country           = Column(String, nullable=True)

    scheduled_receipts = relationship("ScheduledReceipt", back_populates="supplier")