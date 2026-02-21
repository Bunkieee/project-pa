# AI Project Orchestrator (MVP Skeleton)

Monorepo scaffold for a FastAPI + React orchestrator that normalizes email/excel/chat input into one project state:

- Inbox -> Tasks/Procurement -> Planning -> Audit Log
- AI in propose/apply mode only
- Multi-tenant workspaces/projects
- Realtime updates + reminder job hooks

## Repository layout
- `backend/`: FastAPI app, domain/services/infrastructure, Alembic
- `worker/`: Celery entry + jobs
- `web/`: React + TypeScript + Vite UI
- `infra/`: local dev services (Postgres/Redis/MinIO)
- `docs/`: architecture + API contracts + runbook

## MVP status in this scaffold
- Step 1: scaffold + auth + workspace/project CRUD + base UI
- Step 2: inbox API/UI, tasks + today view, reminders hook, audit log, suggestion apply endpoint, websocket push
- Step 3 baseline: email ingest (mock + IMAP adapter), excel template-v1 ingest + snapshot diff, AI classify/extract/propose and draft generation endpoints

## Quick start
1. Copy `.env.example` to `.env`.
2. Start infra:
   - `docker compose -f infra/docker-compose.yml up -d`
3. Run backend:
   - `cd backend && uv sync && uv run alembic upgrade head && uv run uvicorn app.main:app --reload --port 8000`
4. Run worker:
   - `cd worker && uv sync && uv run celery -A celery_app worker -l info`
5. Run web:
   - `cd web && npm install && npm run dev`
