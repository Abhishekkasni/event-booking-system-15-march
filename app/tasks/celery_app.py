from celery import Celery
from app.config import settings
import os

celery_app = Celery(
    "event_booking",
    broker=settings.REDIS_URL,
    backend=None,
    include=["app.tasks.notifications"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=os.getenv("ENVIRONMENT", "development") == "development",
    task_eager_propagates=True,
)