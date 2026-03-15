from app.tasks.celery_app import celery_app
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.notification import Notification
from app.models.booking import Booking
from app.models.user import User


def create_notification(db: Session, user_id: int, message: str):
    notification = Notification(user_id=user_id, message=message)
    db.add(notification)
    db.commit()


@celery_app.task
def send_booking_confirmation(booking_id: int, user_id: int, user_email: str, event_title: str):
    db = SessionLocal()
    try:
        message = f"Your booking for '{event_title}' is confirmed!"
        create_notification(db, user_id, message)
        print(f"[EMAIL] Booking confirmation sent to {user_email} for event '{event_title}'")
    finally:
        db.close()


@celery_app.task
def send_event_update_notification(event_id: int, event_title: str):
    db = SessionLocal()
    try:
        bookings = db.query(Booking).filter(Booking.event_id == event_id).all()
        for booking in bookings:
            user = db.query(User).filter(User.id == booking.user_id).first()
            if user:
                message = f"Event '{event_title}' you booked has been updated. Please check the latest details."
                create_notification(db, user.id, message)
                print(f"[EMAIL] Update notification sent to {user.email} for event '{event_title}'")
    finally:
        db.close()


@celery_app.task
def send_event_cancellation_notification(event_id: int, event_title: str):
    db = SessionLocal()
    try:
        bookings = db.query(Booking).filter(Booking.event_id == event_id).all()
        for booking in bookings:
            user = db.query(User).filter(User.id == booking.user_id).first()
            if user:
                message = f"Unfortunately, event '{event_title}' has been cancelled by the organizer."
                create_notification(db, user.id, message)
                print(f"[EMAIL] Cancellation notification sent to {user.email} for event '{event_title}'")
    finally:
        db.close()