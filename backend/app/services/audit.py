from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import AuditEvent


async def write_audit_event(
    db: AsyncSession,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    event_type: str,
    payload: dict[str, Any],
) -> AuditEvent:
    event = AuditEvent(
        workspace_id=workspace_id,
        project_id=project_id,
        actor_id=actor_id,
        type=event_type,
        payload_json=payload,
    )
    db.add(event)
    await db.flush()
    return event
