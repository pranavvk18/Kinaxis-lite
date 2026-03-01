from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class DemandOrder(Base):
    __tablename__ = "demand_order"

    order_id          = Column(String, primary_key=True, index=True)
    part_id           = Column(String, ForeignKey("part.part_id"), nullable=False)
    site_id           = Column(String, ForeignKey("site.site_id"), nullable=False)
    customer          = Column(String, nullable=False)
    quantity_required = Column(Float, nullable=False)
    due_date          = Column(Date, nullable=False)
    status            = Column(String, default="Open")    # Open, Fulfilled, Cancelled

    part = relationship("Part", back_populates="demand_orders")
    site = relationship("Site", back_populates="demand_orders")