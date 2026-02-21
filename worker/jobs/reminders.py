from __future__ import annotations

try:
    from worker.celery_app import celery_app  # noqa: F401
except ModuleNotFoundError:
    from celery_app import celery_app  # type: ignore  # noqa: F401
from app.infrastructure.queue.tasks import run_daily_digest, send_reminder

__all__ = ["send_reminder", "run_daily_digest"]
