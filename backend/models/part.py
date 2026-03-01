from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class Part(Base):
    __tablename__ = "part"

    part_id      = Column(String, primary_key=True, index=True)
    name         = Column(String, nullable=False)
    description  = Column(String, nullable=True)
    uom          = Column(String, nullable=False)      # Unit of Measure: EA, KG, L, etc.
    lead_time    = Column(Integer, default=0)           # in days
    part_type_id = Column(String, ForeignKey("part_type.type_id"), nullable=False)

    part_type         = relationship("PartType", back_populates="parts")
    on_hand           = relationship("OnHand", back_populates="part")
    scheduled_receipts = relationship("ScheduledReceipt", back_populates="part")
    demand_orders     = relationship("DemandOrder", back_populates="part")