from app.database import Base
from sqlalchemy import Column, Integer, String

class Contestant(Base):
    __tablename__ = "contestants"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
