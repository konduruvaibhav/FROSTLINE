"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  updateProfile,
} from "firebase/auth";
import { auth } from "../../firebase";
import { apiRequest } from "./api";
import type { UserPublic, UserRole } from "./types";

interface AuthContextValue {
  user: UserPublic | null;
  loading: boolean;
  refreshUser: () => Promise<void>;
  login: (email: string, password: string) => Promise<UserPublic>;
  loginWithGoogle: () => Promise<UserPublic>;
  register: (payload: {
    name: string;
    email: string;
    password: string;
    role: UserRole;
    organization_id: string;
  }) => Promise<UserPublic>;
  resetPassword: (email: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const me = await apiRequest<UserPublic>("/api/auth/me");
      setUser(me);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, async (fbUser) => {
      if (fbUser) {
        try {
          const token = await fbUser.getIdToken();
          const me = await apiRequest<UserPublic>("/api/auth/me", {
            headers: { Authorization: `Bearer ${token}` },
          });
          setUser(me);
        } catch {
          setUser(null);
        } finally {
          setLoading(false);
        }
      } else {
        await refreshUser();
      }
    });
    return () => unsubscribe();
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<UserPublic> => {
    const cred = await signInWithEmailAndPassword(auth, email, password);
    const token = await cred.user.getIdToken();
    const me = await apiRequest<UserPublic>("/api/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    });
    setUser(me);
    return me;
  };

  const loginWithGoogle = async (): Promise<UserPublic> => {
    const provider = new GoogleAuthProvider();
    const cred = await signInWithPopup(auth, provider);
    const token = await cred.user.getIdToken();
    const synced = await apiRequest<UserPublic>("/api/auth/firebase/sync", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        name: cred.user.displayName || undefined,
        role: "Field Technician",
        organization_id: "org-frostline-demo",
      }),
    });
    setUser(synced);
    return synced;
  };

  const register = async (payload: {
    name: string;
    email: string;
    password: string;
    role: UserRole;
    organization_id: string;
  }): Promise<UserPublic> => {
    const cred = await createUserWithEmailAndPassword(
      auth,
      payload.email,
      payload.password
    );
    await updateProfile(cred.user, { displayName: payload.name });
    const token = await cred.user.getIdToken();
    const synced = await apiRequest<UserPublic>("/api/auth/firebase/sync", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        name: payload.name,
        role: payload.role,
        organization_id: payload.organization_id,
      }),
    });
    setUser(synced);
    return synced;
  };

  const resetPassword = async (email: string): Promise<void> => {
    await sendPasswordResetEmail(auth, email);
  };

  const logout = async (): Promise<void> => {
    await signOut(auth).catch(() => undefined);
    await apiRequest<{ status: string }>("/api/auth/logout", {
      method: "POST",
    }).catch(() => undefined);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        refreshUser,
        login,
        loginWithGoogle,
        register,
        resetPassword,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
