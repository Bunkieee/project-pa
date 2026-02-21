from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.schemas import TodayViewResponse
from app.core.deps import CurrentUserDep, DBSessionDep, require_project_member
from app.services.today import build_today_view

router = APIRouter()


@router.get("", response_model=TodayViewResponse)
async def get_today_view(
    project_id: uuid.UUID,
    current_user: CurrentUserDep,
    db: DBSessionDep,
) -> TodayViewResponse:
    await require_project_member(project_id=project_id, user_id=current_user.id, db=db)
    payload = await build_today_view(db=db, project_id=project_id)
    return TodayViewResponse.model_validate(payload)
