from celery import Celery
from .config import settings

celery_app = Celery(
    "video_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)
celery_app.conf.update(
    task_track_started=True,
    result_extended=True,
)