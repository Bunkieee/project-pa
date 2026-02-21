from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Reminder, Task
from app.infrastructure.queue.tasks import enqueue_send_reminder


async def schedule_task_reminders(db: AsyncSession, task: Task) -> list[Reminder]:
    if task.due_at is None:
        return []

    checkpoints = [task.due_at - timedelta(days=3), task.due_at - timedelta(days=1), task.due_at]
    reminders: list[Reminder] = []
    for scheduled_at in checkpoints:
        reminder = Reminder(
            target_type="task",
            target_id=uuid.UUID(str(task.id)),
            scheduled_at=scheduled_at,
            channel="email",
        )
        db.add(reminder)
        reminders.append(reminder)
    await db.flush()
    for reminder in reminders:
        enqueue_send_reminder(str(reminder.id))
    return reminders
