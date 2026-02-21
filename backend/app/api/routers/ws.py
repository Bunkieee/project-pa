from __future__ import annotations

import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.security import decode_access_token
from app.infrastructure.db.models import Project, WorkspaceMember
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.realtime.manager import ws_hub

router = APIRouter()


async def _is_allowed(project_id: uuid.UUID, token: str) -> bool:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return False
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError:
        return False

    async with SessionLocal() as db:
        project = await db.get(Project, project_id)
        if project is None:
            return False
        member = (
            await db.execute(
                select(WorkspaceMember).where(
                    WorkspaceMember.workspace_id == project.workspace_id,
                    WorkspaceMember.user_id == user_id,
                )
            )
        ).scalar_one_or_none()
        return member is not None


@router.websocket("/projects/{project_id}")
async def project_ws(websocket: WebSocket, project_id: uuid.UUID) -> None:
    token = websocket.query_params.get("token")
    if token is None or not await _is_allowed(project_id, token):
        await websocket.close(code=4401)
        return

    project_key = str(project_id)
    await ws_hub.connect(project_key, websocket)
    try:
        while True:
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        ws_hub.disconnect(project_key, websocket)
    except Exception:
        ws_hub.disconnect(project_key, websocket)
