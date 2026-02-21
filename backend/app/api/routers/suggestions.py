from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.schemas import SuggestionOut
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.infrastructure.db.models import AISuggestion, Project
from app.infrastructure.realtime.manager import ws_hub
from app.services.audit import write_audit_event
from app.services.suggestions import apply_suggestion

router = APIRouter()


@router.get("", response_model=list[SuggestionOut])
async def list_suggestions(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> list[SuggestionOut]:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    rows = await db.execute(
        select(AISuggestion).where(AISuggestion.project_id == project_id).order_by(AISuggestion.created_at.desc())
    )
    return list(rows.scalars().all())


@router.post("/{suggestion_id}/apply")
async def apply_suggestion_endpoint(
    project_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> dict[str, str]:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    suggestion = await db.get(AISuggestion, suggestion_id)
    if suggestion is None or suggestion.project_id != project_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found")
    if suggestion.applied_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Suggestion already applied")

    apply_result = await apply_suggestion(db, suggestion)
    suggestion.applied_at = datetime.now(UTC)
    suggestion.applied_by = current_user.id

    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project_id,
        actor_id=current_user.id,
        event_type="suggestion.applied",
        payload={"suggestion_id": str(suggestion.id), "result": apply_result},
    )
    await db.commit()

    await ws_hub.broadcast(
        project_id=str(project_id),
        event_type="suggestion.applied",
        payload={"suggestion_id": str(suggestion.id)},
    )
    return {"status": "applied", "suggestion_id": str(suggestion_id)}
