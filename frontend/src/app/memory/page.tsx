"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Brain, Plus, Search } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiRequest } from "@/lib/api";
import type {
  MemoryAuditRecord,
  MemoryRecallResponse,
  MemoryRetainResponse,
} from "@/lib/types";

export default function MemoryExplorerPage() {
  const [activity, setActivity] = useState<MemoryAuditRecord[]>([]);
  const [recallQuery, setRecallQuery] = useState(
    "CR-104 temperature fluctuations after defrost"
  );
  const [recallEq, setRecallEq] = useState("CR-104");
  const [recallResult, setRecallResult] = useState<MemoryRecallResponse | null>(
    null
  );
  const [recalling, setRecalling] = useState(false);

  const [retainForm, setRetainForm] = useState({
    equipment_id: "CR-104",
    incident_summary: "",
    investigation: "",
    intervention: "",
    outcome: "",
    outcome_succeeded: true,
    verification_status: "Verified Success",
  });
  const [retaining, setRetaining] = useState(false);
  const [retainNotice, setRetainNotice] = useState<string | null>(null);

  const loadActivity = useCallback(async () => {
    try {
      const logs = await apiRequest<MemoryAuditRecord[]>("/api/memory/activity");
      setActivity(logs);
    } catch {
      setActivity([]);
    }
  }, []);

  useEffect(() => {
    void loadActivity();
  }, [loadActivity]);

  const handleRecall = async (e: React.FormEvent) => {
    e.preventDefault();
    setRecalling(true);
    try {
      const res = await apiRequest<MemoryRecallResponse>("/api/memory/recall", {
        method: "POST",
        body: JSON.stringify({
          query: recallQuery,
          equipment_id: recallEq || null,
          limit: 10,
        }),
      });
      setRecallResult(res);
      await loadActivity();
    } finally {
      setRecalling(false);
    }
  };

  const handleRetain = async (e: React.FormEvent) => {
    e.preventDefault();
    setRetaining(true);
    setRetainNotice(null);
    try {
      const res = await apiRequest<MemoryRetainResponse>("/api/memory/retain", {
        method: "POST",
        body: JSON.stringify(retainForm),
      });
      if (res.success) {
        setRetainNotice(
          `Retained to Hindsight bank ${res.bank_id} (${res.latency_ms} ms).`
        );
        setRetainForm({
          equipment_id: "CR-104",
          incident_summary: "",
          investigation: "",
          intervention: "",
          outcome: "",
          outcome_succeeded: true,
          verification_status: "Verified Success",
        });
      } else {
        setRetainNotice(`Hindsight retain failed: ${res.error}`);
      }
      await loadActivity();
    } finally {
      setRetaining(false);
    }
  };

  return (
    <AppShell
      title="Memory Explorer"
      subtitle="Live Hindsight retain and recall operations, bank isolation, and audit trail"
    >
      <div className="space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Live Recall */}
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-4">
            <h2 className="text-sm font-medium text-slate-200 flex items-center gap-2">
              <Search className="w-4 h-4 text-sky-400" />
              <span>Execute Hindsight Recall</span>
            </h2>
            <form onSubmit={handleRecall} className="space-y-3">
              <div className="grid grid-cols-3 gap-2">
                <input
                  value={recallEq}
                  onChange={(e) => setRecallEq(e.target.value)}
                  placeholder="Equipment ID"
                  className="px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <input
                  required
                  value={recallQuery}
                  onChange={(e) => setRecallQuery(e.target.value)}
                  placeholder="Search query"
                  className="col-span-2 px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
              </div>
              <button
                type="submit"
                disabled={recalling}
                className="px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
              >
                {recalling ? "Querying Hindsight..." : "Recall Memories"}
              </button>
            </form>

            {recallResult && (
              <div className="space-y-2 pt-2 border-t border-white/[0.06]">
                <div className="flex justify-between text-[11px] font-mono text-slate-400">
                  <span>Bank: {recallResult.bank_id}</span>
                  <span>
                    {recallResult.success
                      ? `${recallResult.results.length} results · ${recallResult.latency_ms} ms`
                      : "Failed"}
                  </span>
                </div>
                {!recallResult.success ? (
                  <div className="rounded border border-rose-500/30 bg-rose-500/10 p-2.5 text-xs text-rose-200">
                    {recallResult.error}
                  </div>
                ) : recallResult.results.length === 0 ? (
                  <p className="text-xs text-slate-400">
                    No matching memories found in Hindsight.
                  </p>
                ) : (
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {recallResult.results.map((r, i) => (
                      <div
                        key={r.memory_id || i}
                        className="rounded border border-white/[0.07] bg-[#0f1217] p-2.5 text-xs space-y-1"
                      >
                        <div className="text-[11px] font-mono text-sky-400">
                          {r.document_id || r.memory_type || "Memory"}
                        </div>
                        <p className="text-slate-200 whitespace-pre-line">{r.text}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Explicit Retain */}
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-4">
            <h2 className="text-sm font-medium text-slate-200 flex items-center gap-2">
              <Plus className="w-4 h-4 text-emerald-400" />
              <span>Retain Operational Experience</span>
            </h2>
            {retainNotice && (
              <div className="rounded border border-sky-500/30 bg-sky-500/10 p-2.5 text-xs text-sky-200">
                {retainNotice}
              </div>
            )}
            <form onSubmit={handleRetain} className="space-y-2.5">
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  value={retainForm.equipment_id}
                  onChange={(e) =>
                    setRetainForm({ ...retainForm, equipment_id: e.target.value })
                  }
                  placeholder="Equipment ID"
                  className="px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <select
                  value={retainForm.outcome_succeeded ? "true" : "false"}
                  onChange={(e) => {
                    const ok = e.target.value === "true";
                    setRetainForm({
                      ...retainForm,
                      outcome_succeeded: ok,
                      verification_status: ok
                        ? "Verified Success"
                        : "Verified Failed",
                    });
                  }}
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                >
                  <option value="true">Verified Success</option>
                  <option value="false">Verified Failed</option>
                </select>
              </div>
              <input
                required
                value={retainForm.incident_summary}
                onChange={(e) =>
                  setRetainForm({ ...retainForm, incident_summary: e.target.value })
                }
                placeholder="Incident summary"
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <input
                required
                value={retainForm.intervention}
                onChange={(e) =>
                  setRetainForm({ ...retainForm, intervention: e.target.value })
                }
                placeholder="Repair intervention performed"
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <input
                required
                value={retainForm.outcome}
                onChange={(e) =>
                  setRetainForm({ ...retainForm, outcome: e.target.value })
                }
                placeholder="Observed outcome"
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <button
                type="submit"
                disabled={retaining}
                className="px-4 py-2 rounded-md border border-white/[0.12] bg-[#181c23] text-slate-100 text-xs font-medium hover:bg-white/[0.08] disabled:opacity-50"
              >
                {retaining ? "Retaining..." : "Retain to Hindsight"}
              </button>
            </form>
          </div>
        </div>

        {/* Audit Trail */}
        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] overflow-hidden">
          <div className="px-4 py-3 border-b border-white/[0.08] flex items-center gap-2">
            <Brain className="w-4 h-4 text-sky-400" />
            <h2 className="text-sm font-medium text-slate-200">
              Recent Hindsight Operation Audit Log ({activity.length})
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#0f1217] text-slate-400 border-b border-white/[0.06]">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Operation</th>
                  <th className="px-4 py-2.5 font-medium">Equipment</th>
                  <th className="px-4 py-2.5 font-medium">Query / Summary</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium text-right">Results</th>
                  <th className="px-4 py-2.5 font-medium text-right">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {activity.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-6 text-center text-slate-400">
                      No Hindsight operations logged yet.
                    </td>
                  </tr>
                ) : (
                  activity.map((a) => (
                    <tr key={a.audit_id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-2.5 font-mono uppercase text-sky-300">
                        {a.operation}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">
                        {a.equipment_id || "—"}
                      </td>
                      <td className="px-4 py-2.5 text-slate-300 max-w-md truncate">
                        {a.query_or_summary}
                      </td>
                      <td className="px-4 py-2.5">
                        {a.success ? (
                          <span className="text-emerald-300">Success</span>
                        ) : (
                          <span className="text-rose-300" title={a.error || ""}>
                            Failed
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-slate-300">
                        {a.result_count}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-slate-400">
                        {a.latency_ms} ms
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
