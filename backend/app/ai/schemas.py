from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SuggestedAction(BaseModel):
    type: Literal["create_task", "update_task", "create_procurement", "update_procurement", "draft_message"]
    payload: dict[str, Any] = Field(default_factory=dict)


class AISource(BaseModel):
    inbox_item_id: str | None = None
    source_ref: str


class AIOrchestrationOutput(BaseModel):
    classification: Literal["info", "change", "risk", "question"]
    extracted_entities: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[AISource] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    notes: str | None = None


class DraftRequest(BaseModel):
    channel: Literal["email", "whatsapp"]
    to: str
    subject: str | None = None
    context: str
    sources: list[AISource] = Field(default_factory=list)


class DraftOutput(BaseModel):
    channel: Literal["email", "whatsapp"]
    to: str
    subject: str | None = None
    body: str
    source_links: list[dict[str, str]] = Field(default_factory=list)
