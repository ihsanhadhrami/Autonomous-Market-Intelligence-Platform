from celery import Celery
from celery.signals import setup_logging

from app.core.config import settings
from app.core.logging import configure_logging

celery_app = Celery(
    "amip",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    worker_max_tasks_per_child=100,
    task_default_retry_delay=60,
    task_time_limit=300,
    timezone="UTC",
    enable_utc=True,
)

# Poll for due sources every minute; the task itself decides which are due
# based on each source's fetch_interval_minutes.
celery_app.conf.beat_schedule = {
    "dispatch-due-sources": {
        "task": "app.workers.tasks.dispatch_due_sources",
        "schedule": 60.0,
    },
}


@setup_logging.connect
def _configure_celery_logging(**_kwargs: object) -> None:
    # Replace Celery's default logging with our JSON formatter.
    configure_logging()
