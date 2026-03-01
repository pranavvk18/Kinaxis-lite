from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from backend.database import Base


class Site(Base):
    __tablename__ = "site"

    site_id   = Column(String, primary_key=True, index=True)
    site_name = Column(String, nullable=False)
    region    = Column(String, nullable=True)        # e.g. North America, APAC
    site_type = Column(String, nullable=False)       # Warehouse, Plant, DC

    on_hand           = relationship("OnHand", back_populates="site")
    scheduled_receipts = relationship("ScheduledReceipt", back_populates="site")
    demand_orders     = relationship("DemandOrder", back_populates="site")