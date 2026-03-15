from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.event import Event
from app.schemas.event import EventCreate, EventUpdate, EventOut
from app.core.dependencies import require_organizer, get_current_user
from app.models.user import User
from app.tasks.notifications import send_event_update_notification, send_event_cancellation_notification

router = APIRouter()

@router.get("/", response_model=List[EventOut])
def list_events(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    return db.query(Event).offset(skip).limit(limit).all()

@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event

@router.post("/", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer)
):
    event = Event(
        **payload.model_dump(),
        seats_left=payload.capacity,
        organizer_id=current_user.id
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event

@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.organizer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your event")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    if payload.capacity is not None:
        event.seats_left = payload.capacity - (event.capacity - event.seats_left)
    db.commit()
    db.refresh(event)
    send_event_update_notification.delay(event.id, event.title)
    return event

@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.organizer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your event")
    send_event_cancellation_notification.delay(event.id, event.title)
    db.delete(event)
    db.commit()
    return {"message": f"Event '{event.title}' deleted and customers notified"}