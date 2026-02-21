from __future__ import annotations

import hashlib
from pathlib import Path
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Project
from app.infrastructure.integrations.email.provider import get_email_provider
from app.infrastructure.integrations.excel.parser import ExcelTemplateParser
from app.services.audit import write_audit_event
from app.services.ingestion import get_checkpoint, upsert_checkpoint, upsert_inbox_item


async def ingest_email_for_project(
    db: AsyncSession,
    *,
    project: Project,
    actor_id: uuid.UUID | None,
) -> dict[str, int]:
    provider = get_email_provider()
    messages = await provider.fetch_new_messages()
    created = 0
    duplicates = 0

    for message in messages:
        content = f"{message.subject}\n\n{message.body}"
        item, is_new = await upsert_inbox_item(
            db,
            project_id=project.id,
            source_type="email",
            source_ref=message.message_id,
            sender=message.sender,
            content=content,
            metadata_json={"subject": message.subject, "received_at": message.received_at.isoformat()},
        )
        if is_new:
            created += 1
            await write_audit_event(
                db=db,
                workspace_id=project.workspace_id,
                project_id=project.id,
                actor_id=actor_id,
                event_type="ingest.email_item.created",
                payload={"inbox_item_id": str(item.id), "source_ref": message.message_id},
            )
        else:
            duplicates += 1

    await db.commit()
    return {"fetched": len(messages), "created": created, "duplicates": duplicates}


async def ingest_excel_snapshot_for_project(
    db: AsyncSession,
    *,
    project: Project,
    folder_path: Path,
    actor_id: uuid.UUID | None,
) -> dict[str, int]:
    parser = ExcelTemplateParser()
    folder_path.mkdir(parents=True, exist_ok=True)
    excel_files = [p for p in folder_path.iterdir() if p.suffix.lower() in {".xlsx", ".xlsm"}]

    checkpoint = await get_checkpoint(
        db,
        source_type="excel_snapshot",
        source_key=str(project.id),
    )
    previous_state = checkpoint.state_json if checkpoint is not None else {}
    current_state: dict[str, str] = {}

    scanned_rows = 0
    created = 0
    changed = 0
    duplicates = 0

    for excel_file in excel_files:
        rows = parser.parse_template_v1(excel_file)
        for row in rows:
            scanned_rows += 1
            row_fingerprint = _fingerprint(row.content, row.metadata)
            source_key = f"{excel_file.name}|{row.source_ref}"
            current_state[source_key] = row_fingerprint
            prev = previous_state.get(source_key)
            if prev == row_fingerprint:
                duplicates += 1
                continue
            row.metadata["snapshot_change"] = "new" if prev is None else "changed"
            row.metadata["snapshot_fingerprint"] = row_fingerprint
            _item, is_new = await upsert_inbox_item(
                db,
                project_id=project.id,
                source_type="excel",
                source_ref=row.source_ref,
                sender=None,
                content=row.content,
                metadata_json=row.metadata,
            )
            if prev is None and is_new:
                created += 1
            elif prev is not None:
                changed += 1
            else:
                duplicates += 1

    await upsert_checkpoint(
        db,
        source_type="excel_snapshot",
        source_key=str(project.id),
        state_json=current_state,
    )

    await write_audit_event(
        db=db,
        workspace_id=project.workspace_id,
        project_id=project.id,
        actor_id=actor_id,
        event_type="ingest.excel_snapshot.completed",
        payload={
            "files": len(excel_files),
            "scanned_rows": scanned_rows,
            "created": created,
            "changed": changed,
            "duplicates": duplicates,
        },
    )
    await db.commit()
    return {
        "files": len(excel_files),
        "scanned_rows": scanned_rows,
        "created": created,
        "changed": changed,
        "duplicates": duplicates,
    }


def _fingerprint(content: str, metadata: dict[str, Any]) -> str:
    raw = f"{content}|{sorted(metadata.items())}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
