from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    location: Optional[str] = None
    date: datetime
    capacity: int

class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    date: Optional[datetime] = None
    capacity: Optional[int] = None

class EventOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    location: Optional[str]
    date: datetime
    capacity: int
    seats_left: int
    organizer_id: int
    created_at: datetime

    class Config:
        from_attributes = True