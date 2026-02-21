from __future__ import annotations

import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.infrastructure.db.models import Project
from app.infrastructure.db.session import SessionLocal
from app.services.ingestion import upsert_inbox_item

router = APIRouter()


class EmailInboundPayload(BaseModel):
    project_id: uuid.UUID
    message_id: str
    sender: str | None = None
    subject: str
    body: str


@router.post("/email/inbound")
async def email_inbound_webhook(payload: EmailInboundPayload) -> dict[str, str]:
    async with SessionLocal() as db:
        project = await db.get(Project, payload.project_id)
        if project is None:
            return {"status": "ignored"}
        content = f"{payload.subject}\n\n{payload.body}"
        _item, created = await upsert_inbox_item(
            db,
            project_id=payload.project_id,
            source_type="email",
            source_ref=payload.message_id,
            sender=payload.sender,
            content=content,
            metadata_json={"subject": payload.subject, "webhook": True},
        )
        await db.commit()
    return {"status": "accepted" if created else "duplicate"}


@router.post("/whatsapp/inbound")
async def whatsapp_inbound_webhook() -> dict[str, str]:
    # Placeholder only for MVP. Outbound remains disabled.
    return {"status": "accepted"}
