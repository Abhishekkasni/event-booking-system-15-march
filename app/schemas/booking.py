from pydantic import BaseModel
from datetime import datetime

class BookingCreate(BaseModel):
    event_id: int
    seats: int = 1

class BookingOut(BaseModel):
    id: int
    event_id: int
    user_id: int
    seats: int
    created_at: datetime

    class Config:
        from_attributes = True