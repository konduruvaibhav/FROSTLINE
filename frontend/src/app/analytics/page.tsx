"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/AppShell";
import { apiRequest } from "@/lib/api";

interface IncidentAnalytics {
  interventions: {
    succeeded: number;
    failed: number;
    unverified: number;
  };
  learning_loop: {
    recommendations_accepted: number;
    recommendations_rejected: number;
    total_feedback_events: number;
  };
  technician_activity: Array<{
    technician: string;
    incidents_handled: number;
    verified_fixes: number;
  }>;
}

export default function AnalyticsPage() {
  const [data, setData] = useState<IncidentAnalytics | null>(null);

  useEffect(() => {
    apiRequest<IncidentAnalytics>("/api/analytics/incidents")
      .then(setData)
      .catch(() => setData(null));
  }, []);

  const interventionChart = data
    ? [
        { name: "Verified Success", count: data.interventions.succeeded },
        { name: "Failed / Recurred", count: data.interventions.failed },
        { name: "Unverified", count: data.interventions.unverified },
      ]
    : [];

  return (
    <AppShell
      title="Analytics & Learning Loop Metrics"
      subtitle="Measured intervention outcomes, technician activity, and feedback verification"
    >
      {!data ? (
        <div className="text-xs text-slate-400 font-mono">
          Loading analytics...
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Verified Interventions</div>
              <div className="mt-2 text-2xl font-mono font-semibold text-emerald-400">
                {data.interventions.succeeded}
              </div>
            </div>
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">Failed Interventions</div>
              <div className="mt-2 text-2xl font-mono font-semibold text-rose-400">
                {data.interventions.failed}
              </div>
            </div>
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <div className="text-xs text-slate-400">
                Learning Loop Feedback Events
              </div>
              <div className="mt-2 text-2xl font-mono font-semibold text-sky-400">
                {data.learning_loop.total_feedback_events}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <h2 className="text-sm font-medium text-slate-200 mb-4">
                Intervention Outcomes
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={interventionChart}>
                    <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#12151a",
                        borderColor: "rgba(255,255,255,0.1)",
                        fontSize: "12px",
                      }}
                    />
                    <Bar dataKey="count" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
              <h2 className="text-sm font-medium text-slate-200 mb-4">
                Technician Activity
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.technician_activity}>
                    <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="technician" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#12151a",
                        borderColor: "rgba(255,255,255,0.1)",
                        fontSize: "12px",
                      }}
                    />
                    <Bar
                      dataKey="incidents_handled"
                      name="Handled"
                      fill="#38bdf8"
                      radius={[3, 3, 0, 0]}
                    />
                    <Bar
                      dataKey="verified_fixes"
                      name="Verified Fixes"
                      fill="#34d399"
                      radius={[3, 3, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
