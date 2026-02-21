from __future__ import annotations

import re
from typing import Any

from app.ai.schemas import DraftOutput, DraftRequest
from app.core.settings import get_settings


class OpenAIClient:
    def __init__(self) -> None:
        self.api_key = get_settings().openai_api_key

    async def run_structured_prompt(self, prompt: str, sources: list[dict[str, str]] | None = None) -> dict:
        text = prompt.lower()
        classification = "info"
        confidence = 0.55
        suggested_actions: list[dict[str, Any]] = []
        extracted = _extract_entities(prompt)

        if "?" in prompt:
            classification = "question"
            confidence = 0.65
        if any(token in text for token in ["risk", "overdue", "vertraging", "delay", "blocked"]):
            classification = "risk"
            confidence = 0.78
            suggested_actions.append(
                {
                    "type": "create_task",
                    "payload": {
                        "title": "Mitigate reported risk",
                        "description": prompt[:400],
                        "priority": 4,
                    },
                }
            )
        elif any(token in text for token in ["update", "changed", "wijzig", "geleverd", "levering"]):
            classification = "change"
            confidence = 0.73
            if extracted.get("supplier") and extracted.get("item"):
                suggested_actions.append(
                    {
                        "type": "create_procurement",
                        "payload": {
                            "supplier": extracted["supplier"],
                            "item": extracted["item"],
                            "status": extracted.get("status", "pending"),
                        },
                    }
                )
            else:
                suggested_actions.append(
                    {
                        "type": "create_task",
                        "payload": {
                            "title": "Review incoming change",
                            "description": prompt[:400],
                            "priority": 3,
                        },
                    }
                )

        if any(token in text for token in ["confirm", "bevestig", "waiting-for"]):
            suggested_actions.append(
                {
                    "type": "draft_message",
                    "payload": {
                        "channel": "email",
                        "to": extracted.get("email_to", "supplier@example.com"),
                        "subject": "Confirmatie verzoek",
                        "context": prompt[:500],
                    },
                }
            )

        return {
            "classification": classification,
            "extracted_entities": extracted,
            "confidence": confidence,
            "sources": sources or [],
            "suggested_actions": suggested_actions,
            "notes": None if suggested_actions else "needs_review",
        }

    async def generate_draft(self, request: DraftRequest) -> DraftOutput:
        subject = request.subject or "Update"
        source_links = [source.model_dump(exclude_none=True) for source in request.sources]
        if request.channel == "email":
            body = (
                "Beste,\n\n"
                "Graag een bevestiging op onderstaande update:\n"
                f"{request.context[:500]}\n\n"
                "Kun je dit vandaag bevestigen?\n\n"
                "Met vriendelijke groet"
            )
        else:
            body = f"Kun je bevestigen: {request.context[:300]}"
        return DraftOutput(
            channel=request.channel,
            to=request.to,
            subject=subject if request.channel == "email" else None,
            body=body,
            source_links=source_links,
        )


def _extract_entities(prompt: str) -> dict[str, str]:
    extracted: dict[str, str] = {}
    supplier_match = re.search(r"supplier[:=]\s*([A-Za-z0-9 ._-]+)", prompt, re.IGNORECASE)
    item_match = re.search(r"item[:=]\s*([A-Za-z0-9 ._-]+)", prompt, re.IGNORECASE)
    status_match = re.search(r"status[:=]\s*([A-Za-z0-9_-]+)", prompt, re.IGNORECASE)
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", prompt)
    date_match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", prompt)
    if supplier_match:
        extracted["supplier"] = supplier_match.group(1).strip()
    if item_match:
        extracted["item"] = item_match.group(1).strip()
    if status_match:
        extracted["status"] = status_match.group(1).strip()
    if email_match:
        extracted["email_to"] = email_match.group(0).strip()
    if date_match:
        extracted["date"] = date_match.group(0)
    return extracted
