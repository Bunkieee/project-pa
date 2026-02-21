import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Box, Button, Card, CardContent, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { api } from "../api/client";
import { useAuth } from "../state/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const auth = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    try {
      setError(null);
      setLoading(true);
      const result =
        mode === "login"
          ? await api.login(email, password)
          : await api.register(email, fullName || "New User", password);
      auth.setAuth(result.access_token, result.user_id, result.email);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box className="login-root">
      <Card sx={{ width: 420, maxWidth: "95vw" }}>
        <CardContent>
          <Stack spacing={2}>
            <Typography variant="h5">AI Project Orchestrator</Typography>
            <ToggleButtonGroup
              value={mode}
              exclusive
              onChange={(_e, value) => value && setMode(value)}
              size="small"
            >
              <ToggleButton value="login">Login</ToggleButton>
              <ToggleButton value="register">Register</ToggleButton>
            </ToggleButtonGroup>
            <TextField label="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
            {mode === "register" ? (
              <TextField label="Full name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
            ) : null}
            <TextField
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {error ? <Typography color="error">{error}</Typography> : null}
            <Button disabled={loading} variant="contained" onClick={submit}>
              {loading ? "Working..." : mode === "login" ? "Login" : "Create account"}
            </Button>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  );
}
