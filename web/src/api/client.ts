export type AuthResponse = {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
};

export type Workspace = {
  id: string;
  name: string;
  created_at: string;
};

export type Project = {
  id: string;
  workspace_id: string;
  name: string;
  created_at: string;
};

export type InboxItem = {
  id: string;
  project_id: string | null;
  source_type: string;
  source_ref: string;
  sender: string | null;
  content: string;
  metadata_json: Record<string, unknown>;
  content_hash: string;
  created_at: string;
};

export type Task = {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  owner_id: string | null;
  due_at: string | null;
  status: string;
  priority: number;
  created_at: string;
  updated_at: string;
};

export type AuditEvent = {
  id: string;
  workspace_id: string;
  project_id: string | null;
  actor_id: string | null;
  type: string;
  payload_json: Record<string, unknown>;
  created_at: string;
};

export type AISuggestion = {
  id: string;
  project_id: string;
  inbox_item_id: string | null;
  type: string;
  payload_json: Record<string, unknown>;
  confidence: number;
  applied_at: string | null;
  applied_by: string | null;
  created_at: string;
};

export type TodayView = {
  due_today: Task[];
  overdue: Task[];
  waiting_for: Array<Record<string, unknown>>;
  top_risks: Array<Record<string, unknown>>;
  new_changes: InboxItem[];
};

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init: RequestInit = {}, token?: string | null): Promise<T> {
  const headers = new Headers(init.headers ?? {});
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export const api = {
  register(email: string, fullName: string, password: string): Promise<AuthResponse> {
    return request<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name: fullName, password })
    });
  },
  login(email: string, password: string): Promise<AuthResponse> {
    return request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    });
  },
  listWorkspaces(token: string): Promise<Workspace[]> {
    return request<Workspace[]>("/workspaces", {}, token);
  },
  createWorkspace(token: string, name: string): Promise<Workspace> {
    return request<Workspace>(
      "/workspaces",
      {
        method: "POST",
        body: JSON.stringify({ name })
      },
      token
    );
  },
  listProjects(token: string, workspaceId: string): Promise<Project[]> {
    return request<Project[]>(`/workspaces/${workspaceId}/projects`, {}, token);
  },
  createProject(token: string, workspaceId: string, name: string): Promise<Project> {
    return request<Project>(
      `/workspaces/${workspaceId}/projects`,
      {
        method: "POST",
        body: JSON.stringify({ name })
      },
      token
    );
  },
  listInbox(token: string, projectId: string): Promise<InboxItem[]> {
    return request<InboxItem[]>(`/projects/${projectId}/inbox-items`, {}, token);
  },
  createInbox(
    token: string,
    projectId: string,
    payload: { source_type: string; source_ref: string; sender?: string; content: string }
  ): Promise<InboxItem> {
    return request<InboxItem>(
      `/projects/${projectId}/inbox-items`,
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
  },
  listTasks(token: string, projectId: string): Promise<Task[]> {
    return request<Task[]>(`/projects/${projectId}/tasks`, {}, token);
  },
  createTask(
    token: string,
    projectId: string,
    payload: { title: string; description?: string; due_at?: string; status?: string; priority?: number }
  ): Promise<Task> {
    return request<Task>(`/projects/${projectId}/tasks`, { method: "POST", body: JSON.stringify(payload) }, token);
  },
  updateTask(token: string, projectId: string, taskId: string, payload: Record<string, unknown>): Promise<Task> {
    return request<Task>(
      `/projects/${projectId}/tasks/${taskId}`,
      { method: "PATCH", body: JSON.stringify(payload) },
      token
    );
  },
  getToday(token: string, projectId: string): Promise<TodayView> {
    return request<TodayView>(`/projects/${projectId}/today`, {}, token);
  },
  listAudit(token: string, projectId: string): Promise<AuditEvent[]> {
    return request<AuditEvent[]>(`/projects/${projectId}/audit-events`, {}, token);
  },
  listSuggestions(token: string, projectId: string): Promise<AISuggestion[]> {
    return request<AISuggestion[]>(`/projects/${projectId}/suggestions`, {}, token);
  },
  applySuggestion(token: string, projectId: string, suggestionId: string): Promise<{ status: string }> {
    return request<{ status: string }>(
      `/projects/${projectId}/suggestions/${suggestionId}/apply`,
      { method: "POST" },
      token
    );
  },
  pullEmail(token: string, projectId: string): Promise<{ status: string; details: Record<string, unknown> }> {
    return request<{ status: string; details: Record<string, unknown> }>(
      `/projects/${projectId}/ingestion/email/pull`,
      { method: "POST" },
      token
    );
  },
  runExcelSnapshot(token: string, projectId: string): Promise<{ status: string; details: Record<string, unknown> }> {
    return request<{ status: string; details: Record<string, unknown> }>(
      `/projects/${projectId}/ingestion/excel/snapshot`,
      { method: "POST" },
      token
    );
  },
  runAi(token: string, projectId: string): Promise<{ status: string; details: Record<string, unknown> }> {
    return request<{ status: string; details: Record<string, unknown> }>(
      `/projects/${projectId}/ai/run`,
      { method: "POST" },
      token
    );
  },
  generateDrafts(token: string, projectId: string): Promise<{ status: string; details: Record<string, unknown> }> {
    return request<{ status: string; details: Record<string, unknown> }>(
      `/projects/${projectId}/ai/drafts/generate`,
      { method: "POST" },
      token
    );
  }
};
