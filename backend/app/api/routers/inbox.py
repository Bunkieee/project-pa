from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import and_, select

from app.api.schemas import InboxItemCreate, InboxItemOut
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.infrastructure.db.models import InboxItem, Project
from app.infrastructure.queue.tasks import enqueue_ai_pipeline
from app.infrastructure.realtime.manager import ws_hub
from app.services.audit import write_audit_event

router = APIRouter()


def make_content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@router.get("", response_model=list[InboxItemOut])
async def list_inbox_items(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> list[InboxItemOut]:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    rows = await db.execute(
        select(InboxItem).where(InboxItem.project_id == project_id).order_by(InboxItem.created_at.desc())
    )
    return list(rows.scalars().all())


@router.post("", response_model=InboxItemOut)
async def create_inbox_item(
    project_id: uuid.UUID,
    payload: InboxItemCreate,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> InboxItemOut:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    content_hash = make_content_hash(payload.content)

    existing = (
        await db.execute(
            select(InboxItem).where(
                and_(
                    InboxItem.project_id == project_id,
                    InboxItem.source_type == payload.source_type,
                    InboxItem.source_ref == payload.source_ref,
                    InboxItem.content_hash == content_hash,
                )
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    item = InboxItem(
        project_id=project_id,
        source_type=payload.source_type,
        source_ref=payload.source_ref,
        sender=payload.sender,
        content=payload.content,
        metadata_json=payload.metadata_json,
        content_hash=content_hash,
    )
    db.add(item)
    await db.flush()

    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project_id,
        actor_id=current_user.id,
        event_type="inbox_item.created",
        payload={"inbox_item_id": str(item.id), "source_type": item.source_type},
    )
    await db.commit()
    await db.refresh(item)

    await ws_hub.broadcast(
        project_id=str(project_id),
        event_type="inbox_item.created",
        payload={"id": str(item.id), "source_type": item.source_type},
    )
    enqueue_ai_pipeline(str(project_id))
    return item
