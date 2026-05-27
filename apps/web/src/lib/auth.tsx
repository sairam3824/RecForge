"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api } from "@/lib/api";
import type { User } from "@/types";

type AuthContextValue = {
  token: string | null;
  user: User | null;
  loading: boolean;
  setSession: (token: string, user: User) => void;
  logout: () => void;
  refreshUser: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const TOKEN_KEY = "recforge.token";
const USER_KEY = "recforge.user";
const TOKEN_ISSUED_KEY = "recforge.token_issued";
const TOKEN_MAX_AGE_MS = 1440 * 60 * 1000; // matches backend ACCESS_TOKEN_EXPIRE_MINUTES

function isTokenExpired(): boolean {
  const issued = window.localStorage.getItem(TOKEN_ISSUED_KEY);
  if (!issued) return false;
  return Date.now() - Number(issued) > TOKEN_MAX_AGE_MS;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
    window.localStorage.removeItem(TOKEN_ISSUED_KEY);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    const storedToken = window.localStorage.getItem(TOKEN_KEY);
    const storedUser = window.localStorage.getItem(USER_KEY);
    if (storedToken && storedUser) {
      if (isTokenExpired()) {
        logout();
      } else {
        setToken(storedToken);
        setUser(JSON.parse(storedUser) as User);
      }
    }
    setLoading(false);
  }, [logout]);

  // Periodically check token expiry
  useEffect(() => {
    if (!token) return;
    const interval = setInterval(() => {
      if (isTokenExpired()) {
        logout();
      }
    }, 60_000);
    return () => clearInterval(interval);
  }, [token, logout]);

  const setSession = useCallback((nextToken: string, nextUser: User) => {
    window.localStorage.setItem(TOKEN_KEY, nextToken);
    window.localStorage.setItem(USER_KEY, JSON.stringify(nextUser));
    window.localStorage.setItem(TOKEN_ISSUED_KEY, String(Date.now()));
    setToken(nextToken);
    setUser(nextUser);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!token) {
      return;
    }
    try {
      const nextUser = await api.me(token);
      window.localStorage.setItem(USER_KEY, JSON.stringify(nextUser));
      setUser(nextUser);
    } catch {
      logout();
    }
  }, [token, logout]);

  const value = useMemo(
    () => ({ token, user, loading, setSession, logout, refreshUser }),
    [token, user, loading, setSession, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}

