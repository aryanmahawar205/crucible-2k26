from pydantic import BaseModel

class BenchmarkSchema(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True
