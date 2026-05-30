from app.database import Base
from sqlalchemy import Column, Integer, String

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
