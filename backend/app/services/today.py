from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import InboxItem, ProcurementItem, Task


async def build_today_view(db: AsyncSession, project_id: uuid.UUID) -> dict[str, Any]:
    now = datetime.now(UTC)
    day_start = datetime(year=now.year, month=now.month, day=now.day, tzinfo=UTC)
    next_day = day_start + timedelta(days=1) - timedelta(microseconds=1)

    due_today_q = (
        select(Task)
        .where(
            Task.project_id == project_id,
            Task.due_at.is_not(None),
            Task.due_at >= day_start,
            Task.due_at <= next_day,
            ~Task.status.in_(["done", "cancelled"]),
        )
        .order_by(Task.due_at.asc())
    )
    overdue_q = (
        select(Task)
        .where(
            Task.project_id == project_id,
            Task.due_at.is_not(None),
            Task.due_at < day_start,
            ~Task.status.in_(["done", "cancelled"]),
        )
        .order_by(Task.due_at.asc())
    )
    waiting_for_q = (
        select(ProcurementItem)
        .where(
            ProcurementItem.project_id == project_id,
            or_(
                ProcurementItem.status.in_(["pending", "waiting-confirmation"]),
                and_(
                    ProcurementItem.confirm_by.is_not(None),
                    ProcurementItem.confirm_by <= next_day,
                ),
            ),
        )
        .order_by(ProcurementItem.confirm_by.asc().nulls_last())
    )
    new_changes_q = (
        select(InboxItem)
        .where(InboxItem.project_id == project_id)
        .order_by(desc(InboxItem.created_at))
        .limit(10)
    )

    due_today = list((await db.execute(due_today_q)).scalars().all())
    overdue = list((await db.execute(overdue_q)).scalars().all())
    waiting_for_items = list((await db.execute(waiting_for_q)).scalars().all())
    new_changes = list((await db.execute(new_changes_q)).scalars().all())

    top_risks: list[dict[str, Any]] = []
    if overdue:
        top_risks.append(
            {
                "type": "overdue_tasks",
                "score": min(1.0, 0.2 * len(overdue) + 0.4),
                "count": len(overdue),
                "message": f"{len(overdue)} overdue tasks",
            }
        )
    if waiting_for_items:
        top_risks.append(
            {
                "type": "waiting_for_confirmations",
                "score": min(1.0, 0.1 * len(waiting_for_items) + 0.3),
                "count": len(waiting_for_items),
                "message": f"{len(waiting_for_items)} procurement confirmations pending",
            }
        )

    waiting_for = [
        {
            "id": str(item.id),
            "supplier": item.supplier,
            "item": item.item,
            "confirm_by": item.confirm_by,
            "need_by": item.need_by,
            "status": item.status,
        }
        for item in waiting_for_items
    ]

    return {
        "due_today": due_today,
        "overdue": overdue,
        "waiting_for": waiting_for,
        "top_risks": top_risks,
        "new_changes": new_changes,
    }
