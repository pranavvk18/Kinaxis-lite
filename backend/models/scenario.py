from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from backend.database import Base


class Scenario(Base):
    __tablename__ = "scenario"

    scenario_id = Column(String, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    description = Column(String, nullable=True, default="")

    # Store params and results as JSON directly in PostgreSQL
    params       = Column(JSONB, nullable=False, default={})
    results      = Column(JSONB, nullable=False, default={})
    base_results = Column(JSONB, nullable=False, default={})

    created_at  = Column(DateTime(timezone=True), server_default=func.now())