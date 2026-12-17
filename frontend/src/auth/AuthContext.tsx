import { useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { authApi } from "../api/endpoints";
import { getTokenExpiry, tokenStore } from "../api/tokenStore";

interface AuthContextValue {
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const MAX_TIMEOUT_MS = 2_147_483_647; // setTimeout's upper limit

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => tokenStore.get());
  const queryClient = useQueryClient();

  // Stay in sync when the API client clears the token after a 401.
  useEffect(() => tokenStore.subscribe(setToken), []);

  // Log out by itself when the token expires.
  useEffect(() => {
    if (!token) return;
    const expiry = getTokenExpiry(token);
    if (expiry === null) return;
    const delay = Math.min(Math.max(expiry - Date.now(), 0), MAX_TIMEOUT_MS);
    const id = window.setTimeout(() => tokenStore.set(null), delay);
    return () => window.clearTimeout(id);
  }, [token]);

  // Don't leave one user's cached data around for the next one.
  useEffect(() => {
    if (!token) queryClient.clear();
  }, [token, queryClient]);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await authApi.login(email, password);
    tokenStore.set(access_token);
  }, []);

  const register = useCallback(
    async (name: string, email: string, password: string) => {
      await authApi.register(name, email, password);
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(() => tokenStore.set(null), []);

  const value = useMemo(
    () => ({ isAuthenticated: token !== null, login, register, logout }),
    [token, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
