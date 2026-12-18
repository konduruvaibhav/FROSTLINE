"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Database, Plus, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { DashboardOverview } from "@/lib/types";

export default function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<DashboardOverview>("/api/analytics/overview");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSeed = async () => {
    setSeeding(true);
    try {
      await apiRequest("/api/demo/seed?retain_to_hindsight=true", {
        method: "POST",
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Seed operation failed");
    } finally {
      setSeeding(false);
    }
  };

  const canSeed =
    user?.role === "Administrator" || user?.role === "Maintenance Manager";

  return (
    <AppShell
      title="Operations Overview"
      subtitle="Live equipment reliability, incident telemetry, and Hindsight memory activity"
      actions={
        <button
          onClick={() => void load()}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-white/[0.1] bg-[#12151a] text-xs font-medium text-slate-200 hover:bg-[#181c23]"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      }
    >
      {error && (
        <div className="mb-4 rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-24 rounded-lg border border-white/[0.08] bg-[#12151a] animate-pulse"
            />
          ))}
        </div>
      ) : !data || data.total_equipment === 0 ? (
        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-8 text-center space-y-4">
          <div className="w-10 h-10 rounded-lg bg-[#181c23] border border-white/[0.08] flex items-center justify-center mx-auto">
            <Database className="w-5 h-5 text-sky-400" />
          </div>
          <div className="max-w-md mx-auto space-y-1">
            <h2 className="text-base font-medium text-slate-100">
              No equipment registered in this organization
            </h2>
            <p className="text-xs text-slate-400">
              Register industrial equipment manually or load the synthetic
              demonstration dataset (15 assets, 30 incidents, and Hindsight
              operational memories).
            </p>
          </div>
          <div className="flex items-center justify-center gap-3">
            <Link
              href="/equipment"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-white/[0.12] text-xs font-medium text-slate-200 hover:bg-white/[0.04]"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Register equipment</span>
            </Link>
            {canSeed && (
              <button
                onClick={handleSeed}
                disabled={seeding}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
              >
                <span>
                  {seeding ? "Seeding Hindsight & MongoDB..." : "Load demo dataset"}
                </span>
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {data.synthetic_records_count > 0 && (
            <div className="flex items-center justify-between rounded-md border border-sky-500/20 bg-sky-500/5 px-3.5 py-2 text-xs text-sky-200">
              <span>
                Includes {data.synthetic_records_count} clearly labeled synthetic
                demonstration records. All statistics are computed live from
                MongoDB and Hindsight logs.
              </span>
              <Link
                href="/demo"
                className="font-medium text-sky-300 hover:underline shrink-0 ml-4"
              >
                Open Before/After Demo
              </Link>
            </div>
          )}

          {/* KPI Grid */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Registered Equipment</div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-semibold font-mono text-slate-100">
                  {data.total_equipment}
                </span>
                <span className="text-xs text-emerald-400 font-mono">
                  {data.operational_equipment} operational
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Active Incidents</div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-semibold font-mono text-slate-100">
                  {data.active_incidents}
                </span>
                <span className="text-xs text-amber-400 font-mono">
                  {data.pending_technician_actions} pending action
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Repeat Incidents</div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-semibold font-mono text-slate-100">
                  {data.repeated_incidents}
                </span>
                <span className="text-xs text-slate-400 font-mono">
                  {data.resolved_incidents} resolved
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Hindsight Operations</div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-semibold font-mono text-sky-400">
                  {data.hindsight_operations_count}
                </span>
                <span className="text-xs text-emerald-400 font-mono">
                  {data.verified_resolutions} verified
                </span>
              </div>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <h2 className="text-sm font-medium text-slate-200 mb-4">
                Maintenance Activity Trends
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.activity_trends}>
                    <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="period" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#12151a",
                        borderColor: "rgba(255,255,255,0.1)",
                        fontSize: "12px",
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="incidents"
                      name="Incidents"
                      stroke="#38bdf8"
                      strokeWidth={2}
                    />
                    <Line
                      type="monotone"
                      dataKey="resolved"
                      name="Resolved"
                      stroke="#34d399"
                      strokeWidth={2}
                    />
                    <Line
                      type="monotone"
                      dataKey="repeats"
                      name="Repeats"
                      stroke="#f59e0b"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <h2 className="text-sm font-medium text-slate-200 mb-4">
                Recurring Fault Categories
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.fault_categories}>
                    <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="category" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#12151a",
                        borderColor: "rgba(255,255,255,0.1)",
                        fontSize: "12px",
                      }}
                    />
                    <Bar dataKey="count" name="Total" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="resolved" name="Resolved" fill="#34d399" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Recent Service Visits */}
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] overflow-hidden">
            <div className="px-4 py-3 border-b border-white/[0.08] flex items-center justify-between">
              <h2 className="text-sm font-medium text-slate-200">
                Recent Service Visits & Incidents
              </h2>
              <Link
                href="/incidents"
                className="text-xs text-sky-400 hover:underline"
              >
                View all incidents
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#0f1217] text-slate-400 border-b border-white/[0.06]">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">Incident</th>
                    <th className="px-4 py-2.5 font-medium">Equipment</th>
                    <th className="px-4 py-2.5 font-medium">Severity</th>
                    <th className="px-4 py-2.5 font-medium">Status</th>
                    <th className="px-4 py-2.5 font-medium">Technician</th>
                    <th className="px-4 py-2.5 font-medium">Pattern</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {data.recent_incidents.map((inc) => (
                    <tr key={inc.incident_id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-2.5 font-mono text-slate-200">
                        {inc.incident_id}
                      </td>
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/equipment/${inc.equipment_id}`}
                          className="font-mono text-sky-400 hover:underline"
                        >
                          {inc.equipment_id}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge label={inc.severity} />
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge label={inc.status} />
                      </td>
                      <td className="px-4 py-2.5 text-slate-300">
                        {inc.technician_name}
                      </td>
                      <td className="px-4 py-2.5">
                        {inc.is_repeat_incident ? (
                          <span className="text-amber-300 font-medium">Repeat</span>
                        ) : (
                          <span className="text-slate-500">Initial</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
