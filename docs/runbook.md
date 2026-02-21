# Runbook (Local Dev)

## 1) Start infrastructure
```bash
docker compose -f infra/docker-compose.yml up -d
```

## 2) Backend
```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

## 3) Worker
```bash
cd worker
uv sync
uv run celery -A celery_app worker -l info
```

## 4) Web
```bash
cd web
npm install
npm run dev
```

## 5) Step 3 manual triggers
```bash
# Pull email (mock or IMAP based on env)
POST /api/v1/projects/{project_id}/ingestion/email/pull

# Scan excel folder for template-v1 updates
POST /api/v1/projects/{project_id}/ingestion/excel/snapshot

# Generate AI suggestions from inbox
POST /api/v1/projects/{project_id}/ai/run

# Generate message drafts from draft_message suggestions
POST /api/v1/projects/{project_id}/ai/drafts/generate
```

## 6) Tests
```bash
cd backend
python -m pytest -q
```

Notes:
- `test_e2e_local.py` requires PostgreSQL reachable on `localhost:5432`.
- Redis is optional for API smoke; queue publish falls back safely if broker is unavailable.

## Operational notes
- All mutating actions append to `audit_events`.
- Reminder scheduling is asynchronous via Celery.
- AI suggestions are never auto-applied.
