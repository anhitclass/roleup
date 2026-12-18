import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { ApiError, api, hasTokens, setLogoutHandler, setTokens } from "./api";
import type { Me } from "./types";

type Status = "loading" | "signedOut" | "forbidden" | "signedIn";

type AuthValue = {
  status: Status;
  me: Me | null;
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>(hasTokens() ? "loading" : "signedOut");
  const [me, setMe] = useState<Me | null>(null);

  const signOut = useCallback(() => {
    setTokens(null);
    setMe(null);
    setStatus("signedOut");
  }, []);

  const loadMe = useCallback(async () => {
    try {
      setMe(await api<Me>("/admin/me/"));
      setStatus("signedIn");
    } catch (error) {
      if (error instanceof ApiError && error.status === 403) setStatus("forbidden");
      else signOut();
    }
  }, [signOut]);

  useEffect(() => {
    setLogoutHandler(signOut);
    if (hasTokens()) void loadMe();
  }, [loadMe, signOut]);

  const signIn = useCallback(
    async (username: string, password: string) => {
      try {
        const tokens = await api<{ access: string; refresh: string }>("/auth/login/", {
          method: "POST",
          body: { username, password },
          auth: false,
        });
        setTokens(tokens);
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) throw new ApiError(401, "Wrong username or password.", null);
        throw error;
      }
      await loadMe();
    },
    [loadMe],
  );

  const value = useMemo(() => ({ status, me, signIn, signOut }), [status, me, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
