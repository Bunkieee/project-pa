from __future__ import annotations

import uuid

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestrator import AIOrchestrator
from app.ai.schemas import DraftRequest
from app.infrastructure.db.models import AISuggestion, InboxItem, MessageDraft, Project
from app.services.audit import write_audit_event


async def run_ai_for_inbox_items(
    db: AsyncSession,
    *,
    project: Project,
    actor_id: uuid.UUID | None,
    limit: int = 20,
) -> dict[str, int]:
    rows = await db.execute(
        select(InboxItem).where(InboxItem.project_id == project.id).order_by(InboxItem.created_at.desc()).limit(limit)
    )
    items = list(rows.scalars().all())
    orchestrator = AIOrchestrator()
    created = 0
    skipped = 0

    for item in items:
        existing = (
            await db.execute(
                select(AISuggestion).where(
                    and_(
                        AISuggestion.project_id == project.id,
                        AISuggestion.inbox_item_id == item.id,
                    )
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            skipped += 1
            continue

        output = await orchestrator.classify_extract_propose(
            item.content,
            sources=[{"inbox_item_id": str(item.id), "source_ref": item.source_ref}],
        )
        for action in output.suggested_actions:
            suggestion = AISuggestion(
                project_id=project.id,
                inbox_item_id=item.id,
                type=action.type,
                payload_json=action.payload,
                confidence=output.confidence,
            )
            db.add(suggestion)
            created += 1
        if not output.suggested_actions:
            suggestion = AISuggestion(
                project_id=project.id,
                inbox_item_id=item.id,
                type="needs_review",
                payload_json={
                    "classification": output.classification,
                    "extracted_entities": output.extracted_entities,
                    "sources": [src.model_dump(exclude_none=True) for src in output.sources],
                    "notes": output.notes or "needs_review",
                },
                confidence=output.confidence,
            )
            db.add(suggestion)
            created += 1

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project.id,
        actor_id=actor_id,
        event_type="ai.pipeline.completed",
        payload={"created": created, "skipped": skipped, "scanned_inbox_items": len(items)},
    )
    await db.commit()
    return {"created": created, "skipped": skipped, "scanned": len(items)}


async def generate_message_drafts_from_suggestions(
    db: AsyncSession,
    *,
    project: Project,
    actor_id: uuid.UUID | None,
    limit: int = 20,
) -> dict[str, int]:
    rows = await db.execute(
        select(AISuggestion)
        .where(AISuggestion.project_id == project.id, AISuggestion.type == "draft_message")
        .order_by(AISuggestion.created_at.desc())
        .limit(limit)
    )
    suggestions = list(rows.scalars().all())
    orchestrator = AIOrchestrator()
    created = 0
    skipped = 0

    for suggestion in suggestions:
        existing_draft = (
            await db.execute(select(MessageDraft).where(MessageDraft.ai_suggestion_id == suggestion.id))
        ).scalar_one_or_none()
        if existing_draft is not None:
            skipped += 1
            continue

        payload = suggestion.payload_json
        request = DraftRequest(
            channel=payload.get("channel", "email"),
            to=payload.get("to", "recipient@example.com"),
            subject=payload.get("subject"),
            context=payload.get("context", ""),
            sources=[
                {"inbox_item_id": str(suggestion.inbox_item_id) if suggestion.inbox_item_id else None, "source_ref": "ai_suggestion"}
            ],
        )
        draft = await orchestrator.generate_draft(request)
        db.add(
            MessageDraft(
                project_id=project.id,
                ai_suggestion_id=suggestion.id,
                channel=draft.channel,
                to=draft.to,
                subject=draft.subject,
                body=draft.body,
                source_links_json=draft.source_links,
                status="draft",
            )
        )
        created += 1

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project.id,
        actor_id=actor_id,
        event_type="ai.drafts.generated",
        payload={"created": created, "skipped": skipped, "from_suggestions": len(suggestions)},
    )
    await db.commit()
    return {"created": created, "skipped": skipped, "source_suggestions": len(suggestions)}
