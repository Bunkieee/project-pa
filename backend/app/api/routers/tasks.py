from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.schemas import TaskCreate, TaskOut, TaskUpdate
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.infrastructure.db.models import Project, Task
from app.infrastructure.realtime.manager import ws_hub
from app.services.audit import write_audit_event
from app.services.reminders import schedule_task_reminders

router = APIRouter()


@router.get("", response_model=list[TaskOut])
async def list_tasks(project_id: uuid.UUID, current_user: CurrentUserDep, db: DBSessionDep) -> list[TaskOut]:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    rows = await db.execute(select(Task).where(Task.project_id == project_id).order_by(Task.created_at.desc()))
    return list(rows.scalars().all())


@router.post("", response_model=TaskOut)
async def create_task(
    project_id: uuid.UUID,
    payload: TaskCreate,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> TaskOut:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    task = Task(project_id=project_id, **payload.model_dump())
    db.add(task)
    await db.flush()
    await schedule_task_reminders(db, task)

    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project_id,
        actor_id=current_user.id,
        event_type="task.created",
        payload={"task_id": str(task.id), "title": task.title},
    )
    await db.commit()
    await db.refresh(task)

    await ws_hub.broadcast(
        project_id=str(project_id),
        event_type="task.created",
        payload={"id": str(task.id), "title": task.title, "status": task.status},
    )
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    project_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: TaskUpdate,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> TaskOut:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    task = await db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(task, key, value)
    await db.flush()

    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project_id,
        actor_id=current_user.id,
        event_type="task.updated",
        payload={"task_id": str(task.id), "changes": changes},
    )
    await db.commit()
    await db.refresh(task)

    await ws_hub.broadcast(
        project_id=str(project_id),
        event_type="task.updated",
        payload={"id": str(task.id), "status": task.status, "due_at": task.due_at},
    )
    return task
