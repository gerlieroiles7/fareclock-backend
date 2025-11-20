from pydantic import BaseModel
from datetime import datetime

class TimezoneSetting(BaseModel):
    timezone: str

class Worker(BaseModel):
    id: str | None = None
    name: str

class Shift(BaseModel):
    id: str | None = None
    worker_id: str
    start: datetime
    end: datetime
    duration: float | None = None
