from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "universal_smart_price_comparison",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    beat_schedule={
        "evaluate-price-alerts-every-30-min": {
            "task": "app.workers.tasks.evaluate_price_alerts",
            "schedule": crontab(minute="*/30"),
        }
    },
)
