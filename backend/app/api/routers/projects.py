from __future__ import annotations

import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.api.schemas import ProjectCreate, ProjectOut
from app.core.deps import CurrentUserDep, DBSessionDep, require_workspace_member
from app.infrastructure.db.models import Project
from app.services.audit import write_audit_event

router = APIRouter()


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    workspace_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> list[ProjectOut]:
    await require_workspace_member(workspace_id=workspace_id, user_id=current_user.id, db=db)
    rows = await db.execute(select(Project).where(Project.workspace_id == workspace_id))
    return list(rows.scalars().all())


@router.post("", response_model=ProjectOut)
async def create_project(
    workspace_id: uuid.UUID,
    payload: ProjectCreate,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> ProjectOut:
    await require_workspace_member(workspace_id=workspace_id, user_id=current_user.id, db=db)
    project = Project(workspace_id=workspace_id, name=payload.name)
    db.add(project)
    await db.flush()
    await write_audit_event(
        db=db,
        workspace_id=workspace_id,
        project_id=project.id,
        actor_id=current_user.id,
        event_type="project.created",
        payload={"name": project.name},
    )
    await db.commit()
    await db.refresh(project)
    return project
