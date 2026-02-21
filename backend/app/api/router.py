from __future__ import annotations

from fastapi import APIRouter

from app.api.routers import (
    ai_ops,
    audit,
    auth,
    inbox,
    ingestion,
    projects,
    suggestions,
    tasks,
    today,
    webhooks,
    workspaces,
    ws,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(projects.router, prefix="/workspaces/{workspace_id}/projects", tags=["projects"])
api_router.include_router(inbox.router, prefix="/projects/{project_id}/inbox-items", tags=["inbox"])
api_router.include_router(tasks.router, prefix="/projects/{project_id}/tasks", tags=["tasks"])
api_router.include_router(today.router, prefix="/projects/{project_id}/today", tags=["today"])
api_router.include_router(
    suggestions.router,
    prefix="/projects/{project_id}/suggestions",
    tags=["suggestions"],
)
api_router.include_router(
    ingestion.router,
    prefix="/projects/{project_id}/ingestion",
    tags=["ingestion"],
)
api_router.include_router(
    ai_ops.router,
    prefix="/projects/{project_id}/ai",
    tags=["ai"],
)
api_router.include_router(audit.router, prefix="/projects/{project_id}/audit-events", tags=["audit"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(ws.router, prefix="/ws", tags=["ws"])
