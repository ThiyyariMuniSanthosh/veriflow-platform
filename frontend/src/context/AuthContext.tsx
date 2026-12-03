import React, { createContext, useContext, useEffect, useState } from "react";
import {
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signOut as firebaseSignOut,
  updateProfile,
} from "firebase/auth";
import { api, getStoredToken, setStoredToken } from "../services/api";
import { auth as firebaseAuth, isFirebaseWebConfigured } from "../services/firebase";
import type { HealthInfo, UserProfile } from "../types";

interface AuthContextValue {
  user: UserProfile | null;
  health: HealthInfo | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [loading, setLoading] = useState(true);

  const loadHealth = async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      setHealth(null);
    }
  };

  const refreshUser = async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
    } catch {
      setStoredToken(null);
      setUser(null);
    }
  };

  useEffect(() => {
    let active = true;
    (async () => {
      await loadHealth();
      if (isFirebaseWebConfigured && firebaseAuth) {
        const unsub = onAuthStateChanged(firebaseAuth, async (fbUser) => {
          if (!active) return;
          if (fbUser) {
            const token = await fbUser.getIdToken();
            setStoredToken(token);
            await refreshUser();
          } else {
            setStoredToken(null);
            setUser(null);
          }
          if (active) setLoading(false);
        });
        return () => unsub();
      } else {
        await refreshUser();
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const login = async (email: string, password: string) => {
    if (isFirebaseWebConfigured && firebaseAuth) {
      const cred = await signInWithEmailAndPassword(firebaseAuth, email, password);
      const token = await cred.user.getIdToken();
      setStoredToken(token);
      await refreshUser();
      return;
    }
    const res = await api.login({ email, password });
    setStoredToken(res.access_token);
    setUser(res.user);
  };

  const register = async (email: string, password: string, displayName: string) => {
    if (isFirebaseWebConfigured && firebaseAuth) {
      const cred = await createUserWithEmailAndPassword(firebaseAuth, email, password);
      await updateProfile(cred.user, { displayName });
      const token = await cred.user.getIdToken(true);
      setStoredToken(token);
      await refreshUser();
      return;
    }
    const res = await api.register({ email, password, display_name: displayName });
    setStoredToken(res.access_token);
    setUser(res.user);
  };

  const logout = async () => {
    if (isFirebaseWebConfigured && firebaseAuth) {
      await firebaseSignOut(firebaseAuth);
    }
    setStoredToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, health, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
