from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import JobRunResponse
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.infrastructure.db.models import Project
from app.services.ai_pipeline import generate_message_drafts_from_suggestions, run_ai_for_inbox_items

router = APIRouter()


@router.post("/run", response_model=JobRunResponse)
async def run_ai_pipeline(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> JobRunResponse:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    details = await run_ai_for_inbox_items(db, project=project, actor_id=current_user.id)
    return JobRunResponse(status="ok", details=details)


@router.post("/drafts/generate", response_model=JobRunResponse)
async def generate_drafts(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> JobRunResponse:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    details = await generate_message_drafts_from_suggestions(db, project=project, actor_id=current_user.id)
    return JobRunResponse(status="ok", details=details)
