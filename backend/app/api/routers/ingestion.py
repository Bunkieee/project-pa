from __future__ import annotations

from pathlib import Path
import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import JobRunResponse
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.core.settings import get_settings
from app.infrastructure.db.models import Project
from app.services.ingest_pipeline import ingest_email_for_project, ingest_excel_snapshot_for_project

router = APIRouter()


@router.post("/email/pull", response_model=JobRunResponse)
async def pull_email(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> JobRunResponse:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    details = await ingest_email_for_project(db, project=project, actor_id=current_user.id)
    return JobRunResponse(status="ok", details=details)


@router.post("/excel/snapshot", response_model=JobRunResponse)
async def run_excel_snapshot(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> JobRunResponse:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    folder = Path(get_settings().excel_watch_folder)
    details = await ingest_excel_snapshot_for_project(
        db,
        project=project,
        folder_path=folder,
        actor_id=current_user.id,
    )
    return JobRunResponse(status="ok", details=details)
