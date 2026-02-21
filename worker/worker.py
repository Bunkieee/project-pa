from __future__ import annotations

try:
    from worker.celery_app import celery_app
except ModuleNotFoundError:
    from celery_app import celery_app

__all__ = ["celery_app"]
