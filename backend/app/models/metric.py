from app.database import Base
from sqlalchemy import Column, Integer, String

class Metric(Base):
    __tablename__ = "metrics"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
