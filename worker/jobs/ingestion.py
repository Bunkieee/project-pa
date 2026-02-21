from __future__ import annotations

try:
    from worker.celery_app import celery_app  # noqa: F401
except ModuleNotFoundError:
    from celery_app import celery_app  # type: ignore  # noqa: F401
from app.infrastructure.queue.tasks import (
    generate_drafts_task,
    poll_email_ingestion,
    run_ai_pipeline_task,
    run_excel_snapshot_ingestion,
)

__all__ = [
    "poll_email_ingestion",
    "run_excel_snapshot_ingestion",
    "run_ai_pipeline_task",
    "generate_drafts_task",
]
