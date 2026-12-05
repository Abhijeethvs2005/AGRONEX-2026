import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getStoredSession, setStoredSession } from "../services/apiClient";
import {
  fetchCurrentIdentity,
  loginAccount,
  logoutAccount,
  registerAccount,
} from "../services/authService";
import { submitOnboarding, updateMyProfile } from "../services/profileService";

const AuthContext = createContext(undefined);

/**
 * Auth state container backed by real FastAPI + Supabase Auth responses
 * and persisted in localStorage across reloads.
 */
export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => getStoredSession());
  const [identity, setIdentity] = useState(null);
  const [authLoading, setAuthLoading] = useState(() => Boolean(getStoredSession()?.access_token));

  const clearSessionState = useCallback(() => {
    setStoredSession(null);
    setSession(null);
    setIdentity(null);
  }, []);

  const refreshIdentity = useCallback(async () => {
    const active = getStoredSession();
    if (!active?.access_token) {
      setIdentity(null);
      setAuthLoading(false);
      return null;
    }

    setAuthLoading(true);
    try {
      const me = await fetchCurrentIdentity();
      setIdentity(me);
      return me;
    } catch (err) {
      if (err?.status === 401) {
        clearSessionState();
      }
      return null;
    } finally {
      setAuthLoading(false);
    }
  }, [clearSessionState]);

  useEffect(() => {
    refreshIdentity();
  }, [refreshIdentity]);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearSessionState();
    };
    window.addEventListener("agronex:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("agronex:unauthorized", handleUnauthorized);
  }, [clearSessionState]);

  const login = useCallback(
    async (credentials) => {
      const result = await loginAccount(credentials);
      setStoredSession(result);
      setSession(result);
      const me = await refreshIdentity();
      return { session: result, identity: me };
    },
    [refreshIdentity],
  );

  const register = useCallback(
    async (payload) => {
      const result = await registerAccount(payload);
      if (result?.session?.access_token) {
        setStoredSession(result.session);
        setSession(result.session);
        const me = await refreshIdentity();
        return { registration: result, identity: me };
      }
      return { registration: result, identity: null };
    },
    [refreshIdentity],
  );

  const logout = useCallback(async () => {
    try {
      if (getStoredSession()?.access_token) {
        await logoutAccount();
      }
    } finally {
      clearSessionState();
    }
  }, [clearSessionState]);

  const saveProfile = useCallback(
    async (payload) => {
      const updated = await updateMyProfile(payload);
      setIdentity((prev) =>
        prev
          ? {
              ...prev,
              profile: updated,
              onboarding_completed: updated.onboarding_completed,
            }
          : prev,
      );
      return updated;
    },
    [],
  );

  const completeOnboarding = useCallback(async (payload) => {
    const result = await submitOnboarding(payload);
    setIdentity((prev) =>
      prev
        ? {
            ...prev,
            profile: result.profile,
            onboarding_completed: true,
          }
        : prev,
    );
    setSession((prev) => {
      if (!prev) return prev;
      const next = {
        ...prev,
        user: { ...prev.user, onboarding_completed: true },
      };
      setStoredSession(next);
      return next;
    });
    return result;
  }, []);

  const isAuthenticated = Boolean(session?.access_token);
  const profile = identity?.profile || null;
  const onboardingCompleted = Boolean(
    identity?.onboarding_completed ?? session?.user?.onboarding_completed,
  );

  return (
    <AuthContext.Provider
      value={{
        session,
        user: identity || session?.user || null,
        profile,
        isAuthenticated,
        onboardingCompleted,
        authLoading,
        login,
        register,
        logout,
        saveProfile,
        completeOnboarding,
        refreshIdentity,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
