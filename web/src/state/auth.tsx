import { createContext, useContext, useMemo, useState } from "react";

type AuthState = {
  token: string | null;
  userId: string | null;
  email: string | null;
  setAuth: (token: string, userId: string, email: string) => void;
  clearAuth: () => void;
};

const AuthContext = createContext<AuthState | undefined>(undefined);

const TOKEN_KEY = "orchestrator_token";
const USER_ID_KEY = "orchestrator_user_id";
const USER_EMAIL_KEY = "orchestrator_user_email";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [userId, setUserId] = useState<string | null>(() => localStorage.getItem(USER_ID_KEY));
  const [email, setEmail] = useState<string | null>(() => localStorage.getItem(USER_EMAIL_KEY));

  const value = useMemo<AuthState>(
    () => ({
      token,
      userId,
      email,
      setAuth: (nextToken: string, nextUserId: string, nextEmail: string) => {
        setToken(nextToken);
        setUserId(nextUserId);
        setEmail(nextEmail);
        localStorage.setItem(TOKEN_KEY, nextToken);
        localStorage.setItem(USER_ID_KEY, nextUserId);
        localStorage.setItem(USER_EMAIL_KEY, nextEmail);
      },
      clearAuth: () => {
        setToken(null);
        setUserId(null);
        setEmail(null);
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_ID_KEY);
        localStorage.removeItem(USER_EMAIL_KEY);
      }
    }),
    [email, token, userId]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
