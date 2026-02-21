from __future__ import annotations

import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.api.schemas import AuditEventOut
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.infrastructure.db.models import AuditEvent

router = APIRouter()


@router.get("", response_model=list[AuditEventOut])
async def list_audit_events(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> list[AuditEventOut]:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    rows = await db.execute(
        select(AuditEvent).where(AuditEvent.project_id == project_id).order_by(AuditEvent.created_at.desc())
    )
    return list(rows.scalars().all())
