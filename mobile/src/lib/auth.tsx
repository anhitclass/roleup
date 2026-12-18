import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { translate, useI18n } from "../i18n";
import { ApiError, api, clearTokens, loadTokens, messageOf, saveTokens, setUnauthorizedHandler } from "./api";
import { unregisterPush } from "./push";
import type { Profile, Tokens } from "./types";

type Status = "loading" | "signedOut" | "signedIn" | "error";

type AuthValue = {
  status: Status;
  profile: Profile | null;
  bootError: string | null;
  signIn: (username: string, password: string) => Promise<void>;
  signUp: (username: string, password: string, email: string, dateOfBirth: string, referralCode: string) => Promise<void>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  setProfile: (profile: Profile) => void;
  retryBoot: () => void;
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { ready, lang } = useI18n();
  const [status, setStatus] = useState<Status>("loading");
  const [profile, setProfileState] = useState<Profile | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);
  const [bootKey, setBootKey] = useState(0);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setProfileState(null);
      setStatus("signedOut");
    });
  }, []);

  // Bhasha load hone ke baad hi session check, taaki server sahi bhasha me jawab de.
  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    (async () => {
      setStatus("loading");
      if (!(await loadTokens())) {
        if (!cancelled) setStatus("signedOut");
        return;
      }
      try {
        const me = await api.me();
        if (cancelled) return;
        setProfileState(me);
        setStatus("signedIn");
      } catch (error) {
        if (cancelled) return;
        if (error instanceof ApiError && error.status === 401) {
          await clearTokens();
          setStatus("signedOut");
        } else {
          setBootError(messageOf(error));
          setStatus("error");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [bootKey, ready]);

  // App ki bhasha server ki profile me bhi rahe: AI plans aur server ke messages isi bhasha me aate hain.
  useEffect(() => {
    if (status !== "signedIn" || !lang) return;
    let cancelled = false;
    (async () => {
      try {
        const me = await api.me();
        const synced = me.language === lang ? me : await api.updateMe({ language: lang });
        if (!cancelled) setProfileState(synced);
      } catch {
        // Agli baar app khulne par sync ho jayega.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [status, lang]);

  const finishAuth = useCallback(async (tokens: Tokens) => {
    await saveTokens(tokens);
    const me = await api.me();
    setProfileState(me);
    setStatus("signedIn");
  }, []);

  const signIn = useCallback(
    async (username: string, password: string) => {
      try {
        await finishAuth(await api.login(username, password));
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          throw new ApiError(401, translate("wrongLogin"));
        }
        throw error;
      }
    },
    [finishAuth],
  );

  const signUp = useCallback(
    async (username: string, password: string, email: string, dateOfBirth: string, referralCode: string) => {
      await finishAuth(await api.register(username, password, email, dateOfBirth, referralCode));
    },
    [finishAuth],
  );

  const signOut = useCallback(async () => {
    // Pehle is phone ka push hatao (iske liye login chahiye), phir tokens
    await unregisterPush();
    await clearTokens();
    setProfileState(null);
    setStatus("signedOut");
  }, []);

  const refreshProfile = useCallback(async () => {
    setProfileState(await api.me());
  }, []);

  const value = useMemo<AuthValue>(
    () => ({
      status,
      profile,
      bootError,
      signIn,
      signUp,
      signOut,
      refreshProfile,
      setProfile: setProfileState,
      retryBoot: () => setBootKey((key) => key + 1),
    }),
    [status, profile, bootError, signIn, signUp, signOut, refreshProfile],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth ko AuthProvider ke andar use karo");
  return value;
}
