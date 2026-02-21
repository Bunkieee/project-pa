from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.schemas import WorkspaceCreate, WorkspaceOut
from app.core.deps import CurrentUserDep, DBSessionDep
from app.infrastructure.db.models import Workspace, WorkspaceMember
from app.services.audit import write_audit_event

router = APIRouter()


@router.get("", response_model=list[WorkspaceOut])
async def list_workspaces(current_user: CurrentUserDep, db: DBSessionDep) -> list[WorkspaceOut]:
    rows = await db.execute(
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == current_user.id)
    )
    return list(rows.scalars().all())


@router.post("", response_model=WorkspaceOut)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> WorkspaceOut:
    workspace = Workspace(name=payload.name)
    db.add(workspace)
    await db.flush()

    membership = WorkspaceMember(workspace_id=workspace.id, user_id=current_user.id, role="admin")
    db.add(membership)

    await write_audit_event(
        db=db,
        workspace_id=workspace.id,
        project_id=None,
        actor_id=current_user.id,
        event_type="workspace.created",
        payload={"name": workspace.name},
    )

    await db.commit()
    await db.refresh(workspace)
    return workspace
