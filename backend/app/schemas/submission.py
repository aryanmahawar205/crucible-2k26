from pydantic import BaseModel

class SubmissionSchema(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True
