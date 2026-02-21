# API Contracts (MVP Step 1/2)

Base path: `/api/v1`

## Auth
- `POST /auth/register`
- `POST /auth/login`

## Workspaces/Projects
- `GET /workspaces`
- `POST /workspaces`
- `GET /workspaces/{workspace_id}/projects`
- `POST /workspaces/{workspace_id}/projects`

## Inbox/Chat
- `GET /projects/{project_id}/inbox-items`
- `POST /projects/{project_id}/inbox-items`

## Tasks
- `GET /projects/{project_id}/tasks`
- `POST /projects/{project_id}/tasks`
- `PATCH /projects/{project_id}/tasks/{task_id}`

## Today View
- `GET /projects/{project_id}/today`

## AI Suggestions
- `GET /projects/{project_id}/suggestions`
- `POST /projects/{project_id}/suggestions/{suggestion_id}/apply`
- `POST /projects/{project_id}/ai/run`
- `POST /projects/{project_id}/ai/drafts/generate`

## Ingestion
- `POST /projects/{project_id}/ingestion/email/pull`
- `POST /projects/{project_id}/ingestion/excel/snapshot`
- `POST /webhooks/email/inbound`

## Audit
- `GET /projects/{project_id}/audit-events`

## Realtime
- `GET /ws/projects/{project_id}?token=<jwt>`
