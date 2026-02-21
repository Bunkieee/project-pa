from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import AISuggestion, MessageDraft, ProcurementItem, Task


async def apply_suggestion(db: AsyncSession, suggestion: AISuggestion) -> dict[str, Any]:
    payload = suggestion.payload_json
    suggestion_type = suggestion.type

    if suggestion_type == "create_task":
        title = str(payload.get("title", "")).strip()
        if not title:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Suggestion missing title")
        task = Task(
            project_id=suggestion.project_id,
            title=title,
            description=payload.get("description"),
            status=payload.get("status", "todo"),
            priority=int(payload.get("priority", 2)),
        )
        db.add(task)
        await db.flush()
        return {"created_task_id": str(task.id)}

    if suggestion_type == "update_procurement":
        item_id = payload.get("procurement_item_id")
        if not item_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Suggestion missing procurement_item_id",
            )
        try:
            item_uuid = uuid.UUID(str(item_id))
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid procurement_item_id",
            ) from exc
        item = await db.get(ProcurementItem, item_uuid)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Procurement item not found")
        if item.project_id != suggestion.project_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Procurement item is outside suggestion project scope",
            )
        if "status" in payload:
            item.status = str(payload["status"])
        if "supplier" in payload:
            item.supplier = str(payload["supplier"])
        if "item" in payload:
            item.item = str(payload["item"])
        return {"updated_procurement_id": str(item.id)}

    if suggestion_type == "create_procurement":
        supplier = str(payload.get("supplier", "")).strip()
        item_name = str(payload.get("item", "")).strip()
        if not supplier or not item_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Suggestion requires supplier and item",
            )
        item = ProcurementItem(
            project_id=suggestion.project_id,
            supplier=supplier,
            item=item_name,
            status=str(payload.get("status", "pending")),
        )
        db.add(item)
        await db.flush()
        return {"created_procurement_id": str(item.id)}

    if suggestion_type == "update_task":
        task_id = payload.get("task_id")
        if not task_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Suggestion missing task_id")
        try:
            task_uuid = uuid.UUID(str(task_id))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid task_id") from exc
        task = await db.get(Task, task_uuid)
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if task.project_id != suggestion.project_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Task is outside suggestion project scope",
            )
        if "title" in payload:
            task.title = str(payload["title"])
        if "description" in payload:
            task.description = str(payload["description"])
        if "status" in payload:
            task.status = str(payload["status"])
        if "priority" in payload:
            task.priority = int(payload["priority"])
        return {"updated_task_id": str(task.id)}

    if suggestion_type == "draft_message":
        existing_draft = (
            await db.execute(select(MessageDraft).where(MessageDraft.ai_suggestion_id == suggestion.id))
        ).scalar_one_or_none()
        if existing_draft is not None:
            return {"created_message_draft_id": str(existing_draft.id), "status": "existing"}

        draft = MessageDraft(
            project_id=suggestion.project_id,
            ai_suggestion_id=suggestion.id,
            channel=str(payload.get("channel", "email")),
            to=str(payload.get("to", "recipient@example.com")),
            subject=payload.get("subject"),
            body=str(payload.get("body", payload.get("context", ""))),
            source_links_json=payload.get("source_links", []),
            status="draft",
        )
        db.add(draft)
        await db.flush()
        return {"created_message_draft_id": str(draft.id)}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported suggestion type: {suggestion_type}",
    )
