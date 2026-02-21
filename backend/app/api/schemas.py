from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: uuid.UUID
    email: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class WorkspaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    created_at: datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    created_at: datetime


class InboxItemCreate(BaseModel):
    source_type: Literal["email", "excel", "chat", "whatsapp"]
    source_ref: str
    sender: str | None = None
    content: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class InboxItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID | None
    source_type: str
    source_ref: str
    sender: str | None
    content: str
    metadata_json: dict[str, Any]
    content_hash: str
    created_at: datetime


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    owner_id: uuid.UUID | None = None
    due_at: datetime | None = None
    status: str = "todo"
    priority: int = Field(default=2, ge=1, le=5)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    owner_id: uuid.UUID | None = None
    due_at: datetime | None = None
    status: str | None = None
    priority: int | None = Field(default=None, ge=1, le=5)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    owner_id: uuid.UUID | None
    due_at: datetime | None
    status: str
    priority: int
    created_at: datetime
    updated_at: datetime


class SuggestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    inbox_item_id: uuid.UUID | None
    type: str
    payload_json: dict[str, Any]
    confidence: float
    applied_at: datetime | None
    applied_by: uuid.UUID | None
    created_at: datetime


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    project_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    type: str
    payload_json: dict[str, Any]
    created_at: datetime


class TodayViewResponse(BaseModel):
    due_today: list[TaskOut]
    overdue: list[TaskOut]
    waiting_for: list[dict[str, Any]]
    top_risks: list[dict[str, Any]]
    new_changes: list[InboxItemOut]


class JobRunResponse(BaseModel):
    status: str
    details: dict[str, int | str]
