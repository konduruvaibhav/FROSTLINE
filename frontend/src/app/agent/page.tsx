"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertTriangle, Brain, CheckCircle2, Send, XCircle } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiRequest } from "@/lib/api";
import type { AgentStructuredResponse, EquipmentRecord } from "@/lib/types";

function AgentWorkspace() {
  const params = useSearchParams();
  const initialEq = params.get("equipment_id") || "CR-104";
  const initialInc = params.get("incident_id") || "";

  const [equipment, setEquipment] = useState<EquipmentRecord[]>([]);
  const [equipmentId, setEquipmentId] = useState(initialEq);
  const [incidentId, setIncidentId] = useState(initialInc);
  const [message, setMessage] = useState(
    `${initialEq} is experiencing temperature fluctuations again after defrost. What happened during previous service visits, what failed, and what should we check?`
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<AgentStructuredResponse | null>(null);

  useEffect(() => {
    apiRequest<EquipmentRecord[]>("/api/equipment")
      .then(setEquipment)
      .catch(() => setEquipment([]));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<AgentStructuredResponse>("/api/agent/chat", {
        method: "POST",
        body: JSON.stringify({
          message,
          equipment_id: equipmentId || null,
          incident_id: incidentId || null,
          session_id: response?.session_id || null,
        }),
      });
      setResponse(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Agent request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form
        onSubmit={handleSubmit}
        className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3"
      >
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">
              Target Equipment
            </label>
            <select
              value={equipmentId}
              onChange={(e) => setEquipmentId(e.target.value)}
              className="w-full px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
            >
              <option value="">All equipment</option>
              {equipment.map((eq) => (
                <option key={eq.equipment_id} value={eq.equipment_id}>
                  {eq.equipment_id} — {eq.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">
              Incident Context (Optional)
            </label>
            <input
              type="text"
              value={incidentId}
              onChange={(e) => setIncidentId(e.target.value)}
              placeholder="e.g. INC-SYN-004"
              className="w-full px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
            >
              <Send className="w-3.5 h-3.5" />
              <span>{loading ? "Recalling & Reasoning..." : "Investigate with FROSTLINE"}</span>
            </button>
          </div>
        </div>

        <textarea
          rows={3}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask FROSTLINE about equipment history, failed repairs, or diagnostic checks..."
          className="w-full px-3 py-2 text-sm rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100 focus:outline-none focus:border-sky-400/60"
        />
      </form>

      {error && (
        <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {response && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-5 space-y-3">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span className="font-mono">Model: {response.model_used}</span>
                <span className="font-mono">
                  Hindsight: {response.hindsight_used ? "Active" : "Unavailable"}
                </span>
              </div>
              {response.hindsight_error && (
                <div className="rounded border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                  Hindsight Warning: {response.hindsight_error}
                </div>
              )}
              <p className="text-sm text-slate-100 leading-relaxed whitespace-pre-line">
                {response.answer}
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-2">
                <h3 className="text-xs font-semibold text-rose-300 flex items-center gap-1.5">
                  <XCircle className="w-4 h-4" />
                  <span>Failed Previous Interventions</span>
                </h3>
                {response.failed_interventions_noted.length === 0 ? (
                  <p className="text-xs text-slate-500">None identified.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                    {response.failed_interventions_noted.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-2">
                <h3 className="text-xs font-semibold text-emerald-300 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Verified Successful Interventions</span>
                </h3>
                {response.successful_interventions_noted.length === 0 ? (
                  <p className="text-xs text-slate-500">None identified.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                    {response.successful_interventions_noted.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3">
              <h3 className="text-xs font-semibold text-sky-300">
                Recommended Checks for Technician Verification
              </h3>
              <ul className="space-y-1.5 text-xs text-slate-200 list-decimal pl-4">
                {response.recommended_checks.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
              {response.hypotheses.length > 0 && (
                <div className="pt-2 border-t border-white/[0.06]">
                  <div className="text-[11px] font-medium text-amber-300 mb-1 flex items-center gap-1">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>Unverified Hypotheses</span>
                  </div>
                  <ul className="space-y-1 text-xs text-slate-400 list-disc pl-4">
                    {response.hypotheses.map((h, i) => (
                      <li key={i}>{h}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>

          {/* Recalled Hindsight Memories */}
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3 h-fit">
            <h3 className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
              <Brain className="w-4 h-4 text-sky-400" />
              <span>Hindsight Memories Used ({response.recalled_memories.length})</span>
            </h3>
            {response.recalled_memories.length === 0 ? (
              <p className="text-xs text-slate-500">
                No historical memories were retrieved from Hindsight for this query.
              </p>
            ) : (
              <div className="space-y-2.5 max-h-[520px] overflow-y-auto pr-1">
                {response.recalled_memories.map((m, i) => (
                  <div
                    key={m.memory_id || i}
                    className="rounded border border-white/[0.07] bg-[#0f1217] p-2.5 text-xs space-y-1"
                  >
                    <div className="text-[11px] font-mono text-sky-400">
                      {m.document_id || m.memory_type || "Memory"}
                    </div>
                    <p className="text-slate-300 whitespace-pre-line">{m.text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function AgentPage() {
  return (
    <AppShell
      title="FROSTLINE AI Agent"
      subtitle="Groq-powered maintenance reasoning grounded in Hindsight persistent memory"
    >
      <Suspense fallback={<div className="text-xs text-slate-400">Loading agent...</div>}>
        <AgentWorkspace />
      </Suspense>
    </AppShell>
  );
}
