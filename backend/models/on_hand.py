from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database import Base


class OnHand(Base):
    __tablename__ = "on_hand"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    part_id      = Column(String, ForeignKey("part.part_id"), nullable=False)
    site_id      = Column(String, ForeignKey("site.site_id"), nullable=False)
    quantity     = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    part = relationship("Part", back_populates="on_hand")
    site = relationship("Site", back_populates="on_hand")