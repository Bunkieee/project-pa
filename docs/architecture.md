# AI Project Orchestrator - Architecture (MVP)

## Goals
- Single source of truth in PostgreSQL.
- AI is propose/apply only.
- Multi-tenant workspaces with RBAC.
- Event-driven processing with lightweight queue + websocket fanout.

## Bounded Layers
- Ingestion layer: email inbound, excel ingest, in-app chat.
- Normalization layer: all incoming data -> `inbox_items`.
- Orchestration/rules: event publication, risk scoring, reminders.
- AI layer: classify/extract/propose/draft with schema-validated outputs.
- Core domain: tasks, procurement, milestones, audit.
- Delivery layer: in-app notifications and email reminders.

## Runtime Components
- `backend` (FastAPI): API, auth, domain services, websocket hub.
- `worker` (Celery): reminder scheduling, ingest polling hooks, digest jobs.
- `postgres`: source of truth.
- `redis`: Celery broker/result backend + lightweight event handoff.
- `minio`: attachment/snapshot storage.
- `web` (React): login, projects, inbox, tasks, today view.

## Event Flow (Step 1 + Step 2)
1. User action (create task/inbox item/apply suggestion) hits API.
2. Service writes domain entity in DB transaction.
3. Service appends `audit_events`.
4. Service schedules async jobs (e.g. reminders) via Celery.
5. Service pushes websocket event to project channel.

## AI Guardrails
- AI output must parse against strict Pydantic schema.
- Suggestions include:
  - `confidence`
  - `sources[]`
  - `suggested_actions[]`
- No auto-apply. Apply is explicit user action and audited.

## Multi-tenancy + RBAC
- Tenant root = `workspaces`.
- `workspace_members` defines role (`admin`/`member`).
- Projects belong to one workspace.
- API authorization checks workspace membership at project boundary.

## Idempotency Strategy
- Inbox dedupe key: `(project_id, source_type, source_ref, content_hash)`.
- Ingestion jobs persist checkpoint/snapshot metadata.
- Retries are safe because create APIs are dedupe aware.
- Excel snapshot state is stored per project in `ingestion_checkpoints`.

## Security/Compliance Baseline
- JWT auth.
- PII-safe logging: redact raw email bodies in error logs.
- Correlation ID per request/job (middleware + job context).
- WhatsApp outbound intentionally stubbed; consent/templates modeled first.
