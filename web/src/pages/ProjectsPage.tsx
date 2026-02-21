import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Box, Button, Card, CardContent, Container, Divider, List, ListItemButton, ListItemText, Stack, TextField, Typography } from "@mui/material";
import { api } from "../api/client";
import { useAuth } from "../state/auth";

export function ProjectsPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [workspaceName, setWorkspaceName] = useState("");
  const [projectName, setProjectName] = useState("");
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string | null>(null);

  const workspacesQuery = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => api.listWorkspaces(auth.token!)
  });

  const selectedWorkspace = useMemo(() => {
    const workspaces = workspacesQuery.data ?? [];
    if (!selectedWorkspaceId && workspaces.length > 0) {
      return workspaces[0];
    }
    return workspaces.find((w) => w.id === selectedWorkspaceId) ?? null;
  }, [selectedWorkspaceId, workspacesQuery.data]);

  const projectsQuery = useQuery({
    queryKey: ["projects", selectedWorkspace?.id],
    queryFn: () => api.listProjects(auth.token!, selectedWorkspace!.id),
    enabled: Boolean(selectedWorkspace?.id)
  });

  const createWorkspace = useMutation({
    mutationFn: (name: string) => api.createWorkspace(auth.token!, name),
    onSuccess: () => {
      setWorkspaceName("");
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    }
  });

  const createProject = useMutation({
    mutationFn: (name: string) => api.createProject(auth.token!, selectedWorkspace!.id, name),
    onSuccess: () => {
      setProjectName("");
      queryClient.invalidateQueries({ queryKey: ["projects", selectedWorkspace?.id] });
    }
  });

  return (
    <Container sx={{ py: 4 }}>
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="h4">Workspaces & Projects</Typography>
        <Button variant="outlined" onClick={auth.clearAuth}>
          Logout
        </Button>
      </Stack>

      <Stack direction={{ xs: "column", md: "row" }} spacing={2}>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Typography variant="h6">Workspaces</Typography>
            <Stack direction="row" spacing={1} sx={{ my: 2 }}>
              <TextField
                fullWidth
                label="New workspace"
                value={workspaceName}
                onChange={(e) => setWorkspaceName(e.target.value)}
              />
              <Button
                variant="contained"
                onClick={() => workspaceName && createWorkspace.mutate(workspaceName)}
              >
                Create
              </Button>
            </Stack>
            <Divider sx={{ my: 1 }} />
            <List>
              {(workspacesQuery.data ?? []).map((workspace) => (
                <ListItemButton
                  key={workspace.id}
                  selected={selectedWorkspace?.id === workspace.id}
                  onClick={() => setSelectedWorkspaceId(workspace.id)}
                >
                  <ListItemText primary={workspace.name} secondary={workspace.id} />
                </ListItemButton>
              ))}
            </List>
          </CardContent>
        </Card>

        <Card sx={{ flex: 2 }}>
          <CardContent>
            <Typography variant="h6">Projects</Typography>
            {selectedWorkspace ? (
              <Box>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  Workspace: {selectedWorkspace.name}
                </Typography>
                <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
                  <TextField
                    fullWidth
                    label="New project"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                  />
                  <Button variant="contained" onClick={() => projectName && createProject.mutate(projectName)}>
                    Add
                  </Button>
                </Stack>
                <List>
                  {(projectsQuery.data ?? []).map((project) => (
                    <ListItemButton
                      key={project.id}
                      onClick={() => navigate(`/workspaces/${selectedWorkspace.id}/projects/${project.id}`)}
                    >
                      <ListItemText primary={project.name} secondary={project.id} />
                    </ListItemButton>
                  ))}
                </List>
              </Box>
            ) : (
              <Typography color="text.secondary">Create/select a workspace first.</Typography>
            )}
          </CardContent>
        </Card>
      </Stack>
    </Container>
  );
}
