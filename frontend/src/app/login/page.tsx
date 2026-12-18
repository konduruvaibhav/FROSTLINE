"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Lock, Mail, ShieldCheck, User } from "lucide-react";
import { FrostlineLogo } from "@/components/FrostlineLogo";
import { ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { UserRole } from "@/lib/types";

export default function LoginPage() {
  const { user, loading, login, loginWithGoogle, register, resetPassword } = useAuth();
  const router = useRouter();

  const [mode, setMode] = useState<"login" | "register" | "reset">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("Field Technician");
  const [orgId, setOrgId] = useState("org-frostline-demo");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && user) {
      router.replace("/dashboard");
    }
  }, [loading, user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
        router.replace("/dashboard");
      } else if (mode === "register") {
        await register({
          name,
          email,
          password,
          role,
          organization_id: orgId,
        });
        router.replace("/dashboard");
      } else {
        await resetPassword(email);
        setNotice("Password reset email sent. Check your inbox.");
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Authentication failed.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      await loginWithGoogle();
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google sign-in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#020D20] flex flex-col justify-between items-center p-4 sm:p-6">
      <div className="w-full flex-1 flex flex-col justify-center items-center">
        <div className="w-full max-w-md space-y-6">
          <div className="flex justify-center sm:justify-start">
            <FrostlineLogo variant="primary" size="lg" theme="dark" animated />
          </div>

        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-6 space-y-5">
          <div className="flex rounded-md bg-[#0b0d10] p-1 border border-white/[0.06]">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
                setNotice(null);
              }}
              className={`flex-1 py-1.5 text-xs font-medium rounded transition-colors ${
                mode === "login"
                  ? "bg-[#1b2029] text-slate-100"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
                setNotice(null);
              }}
              className={`flex-1 py-1.5 text-xs font-medium rounded transition-colors ${
                mode === "register"
                  ? "bg-[#1b2029] text-slate-100"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Register account
            </button>
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-400 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {notice && (
            <div className="flex items-start gap-2 rounded-md border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400 mt-0.5" />
              <span>{notice}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Full name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Marcus Vance"
                    className="w-full pl-9 pr-3 py-2 text-sm rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 placeholder:text-slate-600 focus:outline-none focus:border-sky-400/60"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Work email
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="tech@frostline.io"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 placeholder:text-slate-600 focus:outline-none focus:border-sky-400/60"
                />
              </div>
            </div>

            {mode !== "reset" && (
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-medium text-slate-300">
                    Password
                  </label>
                  {mode === "login" && (
                    <button
                      type="button"
                      onClick={() => {
                        setMode("reset");
                        setError(null);
                        setNotice(null);
                      }}
                      className="text-[11px] text-sky-400 hover:underline"
                    >
                      Forgot password?
                    </button>
                  )}
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full pl-9 pr-3 py-2 text-sm rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 placeholder:text-slate-600 focus:outline-none focus:border-sky-400/60"
                  />
                </div>
              </div>
            )}

            {mode === "register" && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Role
                  </label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as UserRole)}
                    className="w-full px-3 py-2 text-sm rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 focus:outline-none focus:border-sky-400/60"
                  >
                    <option value="Field Technician">Field Technician</option>
                    <option value="Maintenance Manager">Maintenance Manager</option>
                    <option value="Administrator">Administrator</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Organization ID
                  </label>
                  <input
                    type="text"
                    required
                    value={orgId}
                    onChange={(e) => setOrgId(e.target.value)}
                    className="w-full px-3 py-2 text-sm font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 focus:outline-none focus:border-sky-400/60"
                  />
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-md bg-slate-100 text-slate-950 text-sm font-medium hover:bg-white transition-colors disabled:opacity-50"
            >
              {submitting
                ? "Processing..."
                : mode === "login"
                ? "Sign in to FROSTLINE"
                : mode === "register"
                ? "Create Firebase account"
                : "Send password reset email"}
            </button>
          </form>

          {mode !== "reset" && (
            <div className="space-y-3">
              <div className="relative flex items-center">
                <div className="flex-grow border-t border-white/[0.08]" />
                <span className="px-2.5 text-[11px] text-slate-500">or</span>
                <div className="flex-grow border-t border-white/[0.08]" />
              </div>
              <button
                type="button"
                onClick={handleGoogleSignIn}
                disabled={submitting}
                className="w-full py-2 px-4 rounded-md border border-white/[0.12] bg-[#0b0d10] text-slate-200 text-xs font-medium hover:bg-[#181c23] transition-colors disabled:opacity-50"
              >
                Continue with Google
              </button>
            </div>
          )}

          {mode === "reset" && (
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
                setNotice(null);
              }}
              className="w-full text-center text-xs text-slate-400 hover:text-slate-200"
            >
              Back to sign in
            </button>
          )}

          <div className="pt-3 border-t border-white/[0.06] flex items-start gap-2 text-[11px] text-slate-400">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <span>
              Authenticated via Firebase ID tokens verified by FastAPI Firebase
              Admin. No API keys are exposed to the browser.
            </span>
          </div>
        </div>
      </div>
      </div>

      <footer className="w-full max-w-md pt-6 flex items-center justify-between text-[11px] text-slate-500">
        <FrostlineLogo variant="compact" size="xs" theme="dark" />
        <span>Industrial Field Intelligence</span>
      </footer>
    </div>
  );
}
