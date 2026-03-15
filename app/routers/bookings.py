from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.booking import Booking
from app.models.event import Event
from app.schemas.booking import BookingCreate, BookingOut
from app.core.dependencies import require_customer
from app.models.user import User
from app.tasks.notifications import send_booking_confirmation

router = APIRouter()

@router.post("/", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_customer)
):
    event = db.query(Event).filter(Event.id == payload.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.organizer_id == current_user.id:
        raise HTTPException(status_code=400, detail="Organizers cannot book their own event")
    if event.seats_left < payload.seats:
        raise HTTPException(status_code=409, detail=f"Only {event.seats_left} seats left")
    booking = Booking(
        user_id=current_user.id,
        event_id=payload.event_id,
        seats=payload.seats
    )
    event.seats_left -= payload.seats
    db.add(booking)
    db.commit()
    db.refresh(booking)
    send_booking_confirmation.delay(booking.id, current_user.id, current_user.email, event.title)
    return booking

@router.get("/my", response_model=List[BookingOut])
def my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_customer)
):
    return db.query(Booking).filter(Booking.user_id == current_user.id).all()