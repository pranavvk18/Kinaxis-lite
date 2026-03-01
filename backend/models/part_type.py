from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from backend.database import Base


class PartType(Base):
    __tablename__ = "part_type"

    type_id   = Column(String, primary_key=True, index=True)
    type_name = Column(String, nullable=False)       # Raw, WIP, Finished Good
    category  = Column(String, nullable=True)        # e.g. Electronics, Packaging

    parts = relationship("Part", back_populates="part_type")