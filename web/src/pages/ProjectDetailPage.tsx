import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Container,
  Divider,
  List,
  ListItem,
  ListItemText,
  Stack,
  TextField,
  Typography
} from "@mui/material";
import { api } from "../api/client";
import { useAuth } from "../state/auth";

const WS_BASE = import.meta.env.VITE_WS_URL ?? "ws://localhost:8000/api/v1/ws";

export function ProjectDetailPage() {
  const { workspaceId, projectId } = useParams<{ workspaceId: string; projectId: string }>();
  const auth = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [inboxText, setInboxText] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDueAt, setTaskDueAt] = useState("");
  const [jobStatus, setJobStatus] = useState<string>("");

  const inboxQuery = useQuery({
    queryKey: ["inbox", projectId],
    queryFn: () => api.listInbox(auth.token!, projectId!),
    enabled: Boolean(projectId)
  });
  const taskQuery = useQuery({
    queryKey: ["tasks", projectId],
    queryFn: () => api.listTasks(auth.token!, projectId!),
    enabled: Boolean(projectId)
  });
  const todayQuery = useQuery({
    queryKey: ["today", projectId],
    queryFn: () => api.getToday(auth.token!, projectId!),
    enabled: Boolean(projectId)
  });
  const auditQuery = useQuery({
    queryKey: ["audit", projectId],
    queryFn: () => api.listAudit(auth.token!, projectId!),
    enabled: Boolean(projectId)
  });
  const suggestionsQuery = useQuery({
    queryKey: ["suggestions", projectId],
    queryFn: () => api.listSuggestions(auth.token!, projectId!),
    enabled: Boolean(projectId)
  });

  const createInbox = useMutation({
    mutationFn: (content: string) =>
      api.createInbox(auth.token!, projectId!, {
        source_type: "chat",
        source_ref: `chat:${Date.now()}`,
        content
      }),
    onSuccess: () => {
      setInboxText("");
      queryClient.invalidateQueries({ queryKey: ["inbox", projectId] });
      queryClient.invalidateQueries({ queryKey: ["today", projectId] });
    }
  });

  const createTask = useMutation({
    mutationFn: (payload: { title: string; due_at?: string }) => api.createTask(auth.token!, projectId!, payload),
    onSuccess: () => {
      setTaskTitle("");
      setTaskDueAt("");
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["today", projectId] });
    }
  });

  const applySuggestion = useMutation({
    mutationFn: (suggestionId: string) => api.applySuggestion(auth.token!, projectId!, suggestionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["suggestions", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
    }
  });

  const runEmailPull = useMutation({
    mutationFn: () => api.pullEmail(auth.token!, projectId!),
    onSuccess: (result) => {
      setJobStatus(`Email pull: ${JSON.stringify(result.details)}`);
      queryClient.invalidateQueries({ queryKey: ["inbox", projectId] });
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
    }
  });

  const runExcelSnapshot = useMutation({
    mutationFn: () => api.runExcelSnapshot(auth.token!, projectId!),
    onSuccess: (result) => {
      setJobStatus(`Excel snapshot: ${JSON.stringify(result.details)}`);
      queryClient.invalidateQueries({ queryKey: ["inbox", projectId] });
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
      queryClient.invalidateQueries({ queryKey: ["today", projectId] });
    }
  });

  const runAiPipeline = useMutation({
    mutationFn: () => api.runAi(auth.token!, projectId!),
    onSuccess: (result) => {
      setJobStatus(`AI run: ${JSON.stringify(result.details)}`);
      queryClient.invalidateQueries({ queryKey: ["suggestions", projectId] });
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
    }
  });

  const runDraftGeneration = useMutation({
    mutationFn: () => api.generateDrafts(auth.token!, projectId!),
    onSuccess: (result) => {
      setJobStatus(`Draft generation: ${JSON.stringify(result.details)}`);
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
    }
  });

  useEffect(() => {
    if (!projectId || !auth.token) {
      return;
    }
    const socket = new WebSocket(`${WS_BASE}/projects/${projectId}?token=${auth.token}`);
    socket.onmessage = () => {
      queryClient.invalidateQueries({ queryKey: ["inbox", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["today", projectId] });
      queryClient.invalidateQueries({ queryKey: ["audit", projectId] });
    };
    return () => socket.close();
  }, [auth.token, projectId, queryClient]);

  const riskChips = useMemo(
    () =>
      (todayQuery.data?.top_risks ?? []).map((risk, idx) => (
        <Chip
          key={idx}
          label={`${String(risk.type)} (${Math.round(Number(risk.score ?? 0) * 100)}%)`}
          color="warning"
          size="small"
        />
      )),
    [todayQuery.data]
  );

  return (
    <Container sx={{ py: 3 }}>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Button variant="outlined" onClick={() => navigate("/")}>
          Back
        </Button>
        <Button variant="text" onClick={auth.clearAuth}>
          Logout
        </Button>
      </Stack>

      <Typography variant="h4" sx={{ mb: 2 }}>
        Project Workspace
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Workspace: {workspaceId} | Project: {projectId}
      </Typography>

      <Stack direction={{ xs: "column", lg: "row" }} spacing={2}>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">Inbox / Chat</Typography>
            <Stack direction="row" spacing={1} sx={{ my: 2 }}>
              <TextField
                fullWidth
                label="Add chat update"
                value={inboxText}
                onChange={(e) => setInboxText(e.target.value)}
              />
              <Button variant="contained" onClick={() => inboxText && createInbox.mutate(inboxText)}>
                Send
              </Button>
            </Stack>
            <List dense>
              {(inboxQuery.data ?? []).slice(0, 12).map((item) => (
                <ListItem key={item.id}>
                  <ListItemText
                    primary={`${item.source_type}: ${item.content}`}
                    secondary={new Date(item.created_at).toLocaleString()}
                  />
                </ListItem>
              ))}
            </List>
          </CardContent>
        </Card>

        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">Tasks</Typography>
            <Stack spacing={1} sx={{ my: 2 }}>
              <TextField label="Task title" value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} />
              <TextField
                label="Due at"
                type="datetime-local"
                InputLabelProps={{ shrink: true }}
                value={taskDueAt}
                onChange={(e) => setTaskDueAt(e.target.value)}
              />
              <Button
                variant="contained"
                onClick={() =>
                  taskTitle &&
                  createTask.mutate({
                    title: taskTitle,
                    due_at: taskDueAt ? new Date(taskDueAt).toISOString() : undefined
                  })
                }
              >
                Create Task
              </Button>
            </Stack>
            <Divider sx={{ mb: 1 }} />
            <List dense>
              {(taskQuery.data ?? []).slice(0, 12).map((task) => (
                <ListItem key={task.id}>
                  <ListItemText
                    primary={`${task.title} [${task.status}]`}
                    secondary={task.due_at ? new Date(task.due_at).toLocaleString() : "No due date"}
                  />
                </ListItem>
              ))}
            </List>
          </CardContent>
        </Card>
      </Stack>

      <Card sx={{ mt: 2 }}>
        <CardContent>
          <Typography variant="h6">Ingestion & AI Jobs</Typography>
          <Stack direction={{ xs: "column", md: "row" }} spacing={1} sx={{ mt: 1 }}>
            <Button variant="outlined" onClick={() => runEmailPull.mutate()}>
              Pull Email
            </Button>
            <Button variant="outlined" onClick={() => runExcelSnapshot.mutate()}>
              Excel Snapshot
            </Button>
            <Button variant="outlined" onClick={() => runAiPipeline.mutate()}>
              Run AI
            </Button>
            <Button variant="outlined" onClick={() => runDraftGeneration.mutate()}>
              Generate Drafts
            </Button>
          </Stack>
          {jobStatus ? (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              {jobStatus}
            </Typography>
          ) : null}
        </CardContent>
      </Card>

      <Stack direction={{ xs: "column", lg: "row" }} spacing={2} sx={{ mt: 2 }}>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">Today View</Typography>
            <Stack direction="row" spacing={1} sx={{ my: 1, flexWrap: "wrap" }}>
              {riskChips}
            </Stack>
            <Typography variant="subtitle2">Due today: {todayQuery.data?.due_today.length ?? 0}</Typography>
            <Typography variant="subtitle2">Overdue: {todayQuery.data?.overdue.length ?? 0}</Typography>
            <Typography variant="subtitle2">Waiting-for: {todayQuery.data?.waiting_for.length ?? 0}</Typography>
          </CardContent>
        </Card>

        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">AI Suggestions</Typography>
            <List dense>
              {(suggestionsQuery.data ?? []).slice(0, 10).map((suggestion) => (
                <ListItem
                  key={suggestion.id}
                  secondaryAction={
                    suggestion.applied_at ? (
                      <Chip size="small" label="Applied" />
                    ) : (
                      <Button size="small" onClick={() => applySuggestion.mutate(suggestion.id)}>
                        Apply
                      </Button>
                    )
                  }
                >
                  <ListItemText
                    primary={`${suggestion.type} (${Math.round(suggestion.confidence * 100)}%)`}
                    secondary={JSON.stringify(suggestion.payload_json)}
                  />
                </ListItem>
              ))}
            </List>
          </CardContent>
        </Card>

        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">Audit Log</Typography>
            <List dense>
              {(auditQuery.data ?? []).slice(0, 8).map((evt) => (
                <ListItem key={evt.id}>
                  <ListItemText primary={evt.type} secondary={new Date(evt.created_at).toLocaleString()} />
                </ListItem>
              ))}
            </List>
          </CardContent>
        </Card>
      </Stack>
    </Container>
  );
}
