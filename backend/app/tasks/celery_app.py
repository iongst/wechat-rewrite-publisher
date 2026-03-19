from celery import Celery
from celery.signals import worker_process_init
from app.config import settings


@worker_process_init.connect
def _load_runtime_settings(**kwargs):
    from app.core import runtime_settings
    runtime_settings.load()


celery_app = Celery(
    "wechat_reptile",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.scrape_tasks",
        "app.tasks.rewrite_tasks",
        "app.tasks.publish_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)
