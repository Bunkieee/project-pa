from __future__ import annotations

import hashlib
import uuid
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import InboxItem, IngestionCheckpoint


def build_content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


async def upsert_inbox_item(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    source_type: str,
    source_ref: str,
    sender: str | None,
    content: str,
    metadata_json: dict[str, Any] | None = None,
) -> tuple[InboxItem, bool]:
    payload = metadata_json or {}
    content_hash = build_content_hash(content)
    existing = (
        await db.execute(
            select(InboxItem).where(
                and_(
                    InboxItem.project_id == project_id,
                    InboxItem.source_type == source_type,
                    InboxItem.source_ref == source_ref,
                    InboxItem.content_hash == content_hash,
                )
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing, False

    item = InboxItem(
        project_id=project_id,
        source_type=source_type,
        source_ref=source_ref,
        sender=sender,
        content=content,
        metadata_json=payload,
        content_hash=content_hash,
    )
    db.add(item)
    await db.flush()
    return item, True


async def get_checkpoint(
    db: AsyncSession, *, source_type: str, source_key: str
) -> IngestionCheckpoint | None:
    return (
        await db.execute(
            select(IngestionCheckpoint).where(
                IngestionCheckpoint.source_type == source_type,
                IngestionCheckpoint.source_key == source_key,
            )
        )
    ).scalar_one_or_none()


async def upsert_checkpoint(
    db: AsyncSession,
    *,
    source_type: str,
    source_key: str,
    state_json: dict[str, Any],
) -> IngestionCheckpoint:
    checkpoint = await get_checkpoint(db, source_type=source_type, source_key=source_key)
    if checkpoint is None:
        checkpoint = IngestionCheckpoint(
            source_type=source_type,
            source_key=source_key,
            state_json=state_json,
        )
        db.add(checkpoint)
        await db.flush()
        return checkpoint

    checkpoint.state_json = state_json
    await db.flush()
    return checkpoint
