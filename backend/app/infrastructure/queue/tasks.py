from __future__ import annotations

import asyncio
from pathlib import Path
import socket
import uuid
from urllib.parse import urlparse

import structlog
from celery.utils.log import get_task_logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings import Settings, get_settings
from app.infrastructure.db.models import Project
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.queue.celery_app import celery_app
from app.services.ai_pipeline import generate_message_drafts_from_suggestions, run_ai_for_inbox_items
from app.services.ingest_pipeline import ingest_email_for_project, ingest_excel_snapshot_for_project

logger = structlog.get_logger(__name__)
celery_logger = get_task_logger(__name__)


def _redis_reachable(settings: Settings) -> bool:
    parsed = urlparse(settings.redis_url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=0.2):
            return True
    except OSError:
        return False


def _safe_delay(task: object, *args: str) -> bool:
    settings = get_settings()
    if not _redis_reachable(settings):
        logger.warning("queue.broker_unreachable", redis_url=settings.redis_url)
        return False
    try:
        task.delay(*args)  # type: ignore[attr-defined]
        return True
    except Exception as exc:
        logger.warning("queue.enqueue_failed", task=str(task), error=str(exc))
        return False


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_reminder(self: object, reminder_id: str) -> None:
    celery_logger.info("send_reminder called", extra={"reminder_id": reminder_id})


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def run_daily_digest(self: object) -> None:
    logger.info("run_daily_digest.triggered")


def enqueue_send_reminder(reminder_id: str) -> None:
    _safe_delay(send_reminder, reminder_id)


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def poll_email_ingestion(self: object, project_id: str) -> None:
    asyncio.run(_poll_email_ingestion_async(project_id))


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def run_excel_snapshot_ingestion(self: object, project_id: str) -> None:
    asyncio.run(_run_excel_snapshot_ingestion_async(project_id))


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def run_ai_pipeline_task(self: object, project_id: str) -> None:
    asyncio.run(_run_ai_pipeline_async(project_id))


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def generate_drafts_task(self: object, project_id: str) -> None:
    asyncio.run(_generate_drafts_async(project_id))


def enqueue_poll_email_ingestion(project_id: str) -> None:
    _safe_delay(poll_email_ingestion, project_id)


def enqueue_excel_snapshot_ingestion(project_id: str) -> None:
    _safe_delay(run_excel_snapshot_ingestion, project_id)


def enqueue_ai_pipeline(project_id: str) -> None:
    _safe_delay(run_ai_pipeline_task, project_id)


def enqueue_generate_drafts(project_id: str) -> None:
    _safe_delay(generate_drafts_task, project_id)


async def _get_project(db: AsyncSession, project_id: str) -> Project | None:
    try:
        project_uuid = uuid.UUID(project_id)
    except ValueError:
        return None
    return await db.get(Project, project_uuid)


async def _poll_email_ingestion_async(project_id: str) -> None:
    async with SessionLocal() as db:
        project = await _get_project(db, project_id)
        if project is None:
            return
        result = await ingest_email_for_project(db, project=project, actor_id=None)
        logger.info("job.email_ingest.completed", project_id=project_id, result=result)


async def _run_excel_snapshot_ingestion_async(project_id: str) -> None:
    async with SessionLocal() as db:
        project = await _get_project(db, project_id)
        if project is None:
            return
        folder = Path(get_settings().excel_watch_folder)
        result = await ingest_excel_snapshot_for_project(
            db,
            project=project,
            folder_path=folder,
            actor_id=None,
        )
        logger.info("job.excel_snapshot.completed", project_id=project_id, result=result)


async def _run_ai_pipeline_async(project_id: str) -> None:
    async with SessionLocal() as db:
        project = await _get_project(db, project_id)
        if project is None:
            return
        result = await run_ai_for_inbox_items(db, project=project, actor_id=None)
        logger.info("job.ai_pipeline.completed", project_id=project_id, result=result)


async def _generate_drafts_async(project_id: str) -> None:
    async with SessionLocal() as db:
        project = await _get_project(db, project_id)
        if project is None:
            return
        result = await generate_message_drafts_from_suggestions(db, project=project, actor_id=None)
        logger.info("job.ai_drafts.completed", project_id=project_id, result=result)
