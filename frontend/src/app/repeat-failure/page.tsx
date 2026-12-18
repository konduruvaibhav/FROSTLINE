"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Brain, CheckCircle2, Search, XCircle } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type { EquipmentRecord, RepeatFailureAnalysis } from "@/lib/types";

function RepeatFailureWorkspace() {
  const params = useSearchParams();
  const [equipment, setEquipment] = useState<EquipmentRecord[]>([]);
  const [equipmentId, setEquipmentId] = useState(
    params.get("equipment_id") || "CR-104"
  );
  const [symptomsInput, setSymptomsInput] = useState(
    "Temperature fluctuations after defrost"
  );
  const [analysis, setAnalysis] = useState<RepeatFailureAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runAnalysis = useCallback(async (eq: string, syms: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<RepeatFailureAnalysis>(
        "/api/analytics/repeat-failures/analyze",
        {
          method: "POST",
          body: JSON.stringify({
            equipment_id: eq,
            symptoms: syms
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
          }),
        }
      );
      setAnalysis(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    apiRequest<EquipmentRecord[]>("/api/equipment")
      .then((list) => {
        setEquipment(list);
        if (list.length > 0) {
          void runAnalysis(equipmentId, symptomsInput);
        }
      })
      .catch(() => setEquipment([]));
  }, [equipmentId, runAnalysis, symptomsInput]);

  return (
    <div className="space-y-6">
      <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">
            Equipment Asset
          </label>
          <select
            value={equipmentId}
            onChange={(e) => setEquipmentId(e.target.value)}
            className="w-full px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
          >
            {equipment.map((eq) => (
              <option key={eq.equipment_id} value={eq.equipment_id}>
                {eq.equipment_id} — {eq.name}
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2">
          <label className="block text-[11px] text-slate-400 mb-1">
            Current Symptoms
          </label>
          <input
            type="text"
            value={symptomsInput}
            onChange={(e) => setSymptomsInput(e.target.value)}
            className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
          />
        </div>
        <button
          onClick={() => void runAnalysis(equipmentId, symptomsInput)}
          disabled={loading}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
        >
          <Search className="w-3.5 h-3.5" />
          <span>{loading ? "Analyzing..." : "Analyze Patterns"}</span>
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {analysis && (
        <div className="space-y-6">
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-2">
            <div className="text-xs font-medium text-sky-300">
              Evidence Synthesis — {analysis.equipment_id} ({analysis.equipment_name})
            </div>
            <p className="text-sm text-slate-200">{analysis.synthesis}</p>
            {analysis.hindsight_error && (
              <div className="text-xs text-amber-300">
                Hindsight Note: {analysis.hindsight_error}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-lg border border-rose-500/20 bg-[#12151a] p-4 space-y-3">
              <h3 className="text-xs font-semibold text-rose-300 flex items-center gap-1.5">
                <XCircle className="w-4 h-4" />
                <span>
                  Unsuccessful Interventions ({analysis.failed_interventions.length})
                </span>
              </h3>
              {analysis.failed_interventions.length === 0 ? (
                <p className="text-xs text-slate-500">No failed interventions recorded.</p>
              ) : (
                analysis.failed_interventions.map((item) => (
                  <div
                    key={item.incident_id}
                    className="rounded border border-white/[0.07] bg-[#0f1217] p-3 text-xs space-y-1"
                  >
                    <div className="flex justify-between font-mono text-slate-400">
                      <span>
                        {item.equipment_id} · {item.incident_id}
                      </span>
                      <span>{item.same_equipment ? "Same Unit" : "Peer Unit"}</span>
                    </div>
                    <div className="text-slate-100 font-medium">{item.intervention}</div>
                    <div className="text-slate-400">
                      Symptoms: {item.symptoms.join(", ")}
                    </div>
                    <StatusBadge label={item.verification_status} />
                  </div>
                ))
              )}
            </div>

            <div className="rounded-lg border border-emerald-500/20 bg-[#12151a] p-4 space-y-3">
              <h3 className="text-xs font-semibold text-emerald-300 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                <span>
                  Verified Successful Interventions (
                  {analysis.successful_interventions.length})
                </span>
              </h3>
              {analysis.successful_interventions.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No verified successful interventions recorded.
                </p>
              ) : (
                analysis.successful_interventions.map((item) => (
                  <div
                    key={item.incident_id}
                    className="rounded border border-white/[0.07] bg-[#0f1217] p-3 text-xs space-y-1"
                  >
                    <div className="flex justify-between font-mono text-slate-400">
                      <span>
                        {item.equipment_id} · {item.incident_id}
                      </span>
                      <span>{item.same_equipment ? "Same Unit" : "Peer Unit"}</span>
                    </div>
                    <div className="text-slate-100 font-medium">{item.intervention}</div>
                    <div className="text-slate-400">
                      Symptoms: {item.symptoms.join(", ")}
                    </div>
                    <StatusBadge label={item.verification_status} />
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-2">
              <h3 className="text-xs font-semibold text-slate-200">
                Technician Verification Checklist
              </h3>
              <ul className="space-y-1.5 text-xs text-slate-300 list-decimal pl-4">
                {analysis.recommended_verification_steps.map((s, idx) => (
                  <li key={idx}>{s}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-2">
              <h3 className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <Brain className="w-4 h-4 text-sky-400" />
                <span>Hindsight Recalled Context ({analysis.hindsight_memories.length})</span>
              </h3>
              {analysis.hindsight_memories.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No Hindsight memories retrieved.
                </p>
              ) : (
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {analysis.hindsight_memories.map((m, idx) => (
                    <div
                      key={m.memory_id || idx}
                      className="rounded border border-white/[0.06] bg-[#0f1217] p-2.5 text-xs text-slate-300"
                    >
                      {m.text}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function RepeatFailurePage() {
  return (
    <AppShell
      title="Repeat-Failure Intelligence"
      subtitle="Distinguish same-unit vs peer-unit history and failed vs verified interventions"
    >
      <Suspense fallback={<div className="text-xs text-slate-400">Loading...</div>}>
        <RepeatFailureWorkspace />
      </Suspense>
    </AppShell>
  );
}
