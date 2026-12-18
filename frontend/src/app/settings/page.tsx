"use client";

import React, { useEffect, useState } from "react";
import { Database, RefreshCw, Shield, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { HealthStatus } from "@/lib/types";

export default function SettingsPage() {
  const { user } = useAuth();
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadHealth = () => {
    apiRequest<HealthStatus>("/api/health")
      .then(setHealth)
      .catch(() => setHealth(null));
  };

  useEffect(() => {
    loadHealth();
  }, []);

  const canManageDemo =
    user?.role === "Administrator" || user?.role === "Maintenance Manager";

  const handleSeed = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiRequest<{
        equipment_seeded: number;
        incidents_seeded: number;
        hindsight_memories_retained: number;
        hindsight_retain_errors: number;
      }>("/api/demo/seed?retain_to_hindsight=true", { method: "POST" });
      setNotice(
        `Seeded ${res.equipment_seeded} equipment, ${res.incidents_seeded} incidents, ` +
          `${res.hindsight_memories_retained} Hindsight memories (${res.hindsight_retain_errors} retain errors).`
      );
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Seed failed");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiRequest<{
        equipment_deleted: number;
        incidents_deleted: number;
      }>("/api/demo/reset", { method: "POST" });
      setNotice(
        `Removed ${res.equipment_deleted} synthetic equipment and ${res.incidents_deleted} synthetic incidents. Production records untouched.`
      );
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Reset failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell
      title="Settings & System Diagnostics"
      subtitle="Service health, organization isolation, and demonstration environment controls"
    >
      <div className="space-y-6 max-w-3xl">
        {notice && (
          <div className="rounded-md border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-200">
            {notice}
          </div>
        )}

        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-slate-200 flex items-center gap-2">
              <Shield className="w-4 h-4 text-sky-400" />
              <span>Service Connectivity</span>
            </h2>
            <button
              onClick={loadHealth}
              className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Re-check</span>
            </button>
          </div>
          {health && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="rounded border border-white/[0.07] bg-[#0f1217] p-3">
                <div className="text-slate-400">Backend API</div>
                <div className="mt-1 font-mono text-emerald-300">
                  {health.backend.status} ({health.backend.environment})
                </div>
              </div>
              <div className="rounded border border-white/[0.07] bg-[#0f1217] p-3">
                <div className="text-slate-400">MongoDB</div>
                <div className="mt-1 font-mono text-slate-200">
                  {health.mongodb.status} — {health.mongodb.detail}
                </div>
              </div>
              <div className="rounded border border-white/[0.07] bg-[#0f1217] p-3">
                <div className="text-slate-400">Groq LLM</div>
                <div className="mt-1 font-mono text-slate-200">
                  {health.groq.status} ({health.groq.model})
                </div>
              </div>
              <div className="rounded border border-white/[0.07] bg-[#0f1217] p-3">
                <div className="text-slate-400">Hindsight Memory</div>
                <div className="mt-1 font-mono text-slate-200">
                  {health.hindsight.status} — {health.hindsight.detail}
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-5 space-y-3">
          <h2 className="text-sm font-medium text-slate-200 flex items-center gap-2">
            <Database className="w-4 h-4 text-sky-400" />
            <span>Demonstration Dataset Controls</span>
          </h2>
          <p className="text-xs text-slate-400">
            Idempotently seed 15 synthetic equipment assets, 30 historical
            incidents, and Hindsight operational memories, or reset synthetic
            records without affecting production data.
          </p>
          {canManageDemo ? (
            <div className="flex flex-wrap gap-3">
              <button
                onClick={handleSeed}
                disabled={busy}
                className="px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
              >
                Seed Demo Data & Retain Memories
              </button>
              <button
                onClick={handleReset}
                disabled={busy}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs font-medium hover:bg-rose-500/20 disabled:opacity-50"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Reset Synthetic Data Only</span>
              </button>
            </div>
          ) : (
            <p className="text-xs text-amber-300">
              Administrator or Maintenance Manager role required to seed or reset
              demonstration data.
            </p>
          )}
        </div>
      </div>
    </AppShell>
  );
}
