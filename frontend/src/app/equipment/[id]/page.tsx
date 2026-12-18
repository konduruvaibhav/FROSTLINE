"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Bot, Brain, Repeat } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type {
  EquipmentRecord,
  IncidentRecord,
  MemoryRecallResponse,
} from "@/lib/types";

export default function EquipmentDetailPage() {
  const params = useParams<{ id: string }>();
  const eqId = params.id;

  const [equipment, setEquipment] = useState<EquipmentRecord | null>(null);
  const [incidents, setIncidents] = useState<IncidentRecord[]>([]);
  const [memories, setMemories] = useState<MemoryRecallResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [eq, incs, mem] = await Promise.all([
          apiRequest<EquipmentRecord>(`/api/equipment/${eqId}`),
          apiRequest<IncidentRecord[]>(
            `/api/incidents?equipment_id=${encodeURIComponent(eqId)}`
          ),
          apiRequest<MemoryRecallResponse>(
            `/api/memory/equipment/${encodeURIComponent(eqId)}`
          ),
        ]);
        setEquipment(eq);
        setIncidents(incs);
        setMemories(mem);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load equipment");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [eqId]);

  return (
    <AppShell
      title={equipment ? `${equipment.equipment_id} — ${equipment.name}` : eqId}
      subtitle="Asset specifications, incident timeline, and Hindsight persistent memories"
      actions={
        <div className="flex items-center gap-2">
          <Link
            href={`/agent?equipment_id=${encodeURIComponent(eqId)}`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white"
          >
            <Bot className="w-3.5 h-3.5" />
            <span>Ask AI Agent</span>
          </Link>
          <Link
            href={`/repeat-failure?equipment_id=${encodeURIComponent(eqId)}`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-white/[0.1] bg-[#12151a] text-xs font-medium text-slate-200 hover:bg-[#181c23]"
          >
            <Repeat className="w-3.5 h-3.5" />
            <span>Repeat-Failure View</span>
          </Link>
        </div>
      }
    >
      {error && (
        <div className="mb-4 rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {loading || !equipment ? (
        <div className="text-xs text-slate-400 font-mono">
          Loading asset intelligence...
        </div>
      ) : (
        <div className="space-y-6">
          {/* Asset Metadata */}
          <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
            <div>
              <div className="text-slate-500">Status</div>
              <div className="mt-1">
                <StatusBadge label={equipment.status} />
              </div>
            </div>
            <div>
              <div className="text-slate-500">Manufacturer / Model</div>
              <div className="mt-1 text-slate-200">
                {equipment.manufacturer} {equipment.model}
              </div>
            </div>
            <div>
              <div className="text-slate-500">Location</div>
              <div className="mt-1 text-slate-200">{equipment.location}</div>
            </div>
            <div>
              <div className="text-slate-500">Operating Environment</div>
              <div className="mt-1 text-slate-200">
                {equipment.operating_environment}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Incident Timeline */}
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3">
              <h2 className="text-sm font-medium text-slate-200">
                Incident & Intervention Timeline ({incidents.length})
              </h2>
              {incidents.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No incidents recorded for this asset yet.
                </p>
              ) : (
                <div className="space-y-3">
                  {incidents.map((inc) => (
                    <div
                      key={inc.incident_id}
                      className="rounded-md border border-white/[0.07] bg-[#0f1217] p-3 space-y-2 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-slate-200 font-medium">
                          {inc.incident_id}
                        </span>
                        <div className="flex items-center gap-1.5">
                          <StatusBadge label={inc.severity} />
                          <StatusBadge label={inc.status} />
                        </div>
                      </div>
                      <p className="text-slate-300">{inc.description}</p>
                      {inc.intervention_performed && (
                        <div className="pt-1 border-t border-white/[0.06] space-y-1">
                          <div className="text-slate-400">
                            <span className="text-slate-300 font-medium">
                              Intervention:
                            </span>{" "}
                            {inc.intervention_performed}
                          </div>
                          <div className="flex items-center gap-2">
                            <StatusBadge label={inc.verification_status} />
                            {inc.hindsight_retained && (
                              <span className="text-[11px] font-mono text-sky-400">
                                Retained in Hindsight
                              </span>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Related Hindsight Memories */}
            <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-medium text-slate-200 flex items-center gap-2">
                  <Brain className="w-4 h-4 text-sky-400" />
                  <span>Recalled Hindsight Memories</span>
                </h2>
                {memories && (
                  <span className="text-[11px] font-mono text-slate-400">
                    {memories.latency_ms} ms
                  </span>
                )}
              </div>

              {memories && !memories.success ? (
                <div className="rounded-md border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                  Hindsight recall unavailable: {memories.error}
                </div>
              ) : memories && memories.results.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No Hindsight memories found for {eqId}. Resolve an incident
                  with verification to retain operational knowledge.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {memories?.results.map((m, idx) => (
                    <div
                      key={m.memory_id || idx}
                      className="rounded-md border border-white/[0.07] bg-[#0f1217] p-3 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
                        <span>{m.document_id || "Hindsight Memory"}</span>
                        <span>{m.memory_type || "fact"}</span>
                      </div>
                      <p className="text-slate-200 whitespace-pre-line">{m.text}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
