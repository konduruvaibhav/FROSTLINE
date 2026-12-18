"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Bot, CheckCircle2, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type {
  EquipmentRecord,
  IncidentRecord,
  IncidentSeverity,
  VerificationStatus,
} from "@/lib/types";

export default function IncidentsPage() {
  const [incidents, setIncidents] = useState<IncidentRecord[]>([]);
  const [equipment, setEquipment] = useState<EquipmentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [resolving, setResolving] = useState<IncidentRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [createForm, setCreateForm] = useState({
    equipment_id: "CR-104",
    symptoms: "",
    description: "",
    severity: "High" as IncidentSeverity,
    fault_category: "Drainage / Defrost",
    environmental_conditions: "2C ambient, high humidity",
  });

  const [resolveForm, setResolveForm] = useState({
    intervention_performed: "",
    resolution_summary: "",
    outcome_succeeded: true,
    verification_status: "Verified Success" as VerificationStatus,
    recommendation_accepted: true,
    technician_feedback: "",
    retain_to_hindsight: true,
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [incs, eqs] = await Promise.all([
        apiRequest<IncidentRecord[]>("/api/incidents"),
        apiRequest<EquipmentRecord[]>("/api/equipment"),
      ]);
      setIncidents(incs);
      setEquipment(eqs);
      if (eqs.length > 0 && !eqs.some((e) => e.equipment_id === createForm.equipment_id)) {
        setCreateForm((prev) => ({ ...prev, equipment_id: eqs[0].equipment_id }));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load incidents");
    } finally {
      setLoading(false);
    }
  }, [createForm.equipment_id]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest<IncidentRecord>("/api/incidents", {
        method: "POST",
        body: JSON.stringify({
          equipment_id: createForm.equipment_id,
          reported_symptoms: createForm.symptoms
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          description: createForm.description,
          severity: createForm.severity,
          fault_category: createForm.fault_category,
          environmental_conditions: createForm.environmental_conditions,
        }),
      });
      setShowCreate(false);
      setCreateForm((prev) => ({ ...prev, symptoms: "", description: "" }));
      setNotice(`Incident ${created.incident_id} reported.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to report incident");
    }
  };

  const handleResolve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resolving) return;
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{
        incident: IncidentRecord;
        retain_error?: string | null;
      }>(`/api/incidents/${resolving.incident_id}/resolve`, {
        method: "POST",
        body: JSON.stringify(resolveForm),
      });
      setResolving(null);
      if (res.retain_error) {
        setNotice(
          `Incident ${res.incident.incident_id} updated, but Hindsight retain reported: ${res.retain_error}`
        );
      } else {
        setNotice(
          `Incident ${res.incident.incident_id} verified and retained in Hindsight.`
        );
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve incident");
    }
  };

  return (
    <AppShell
      title="Incident Management"
      subtitle="Report equipment failures, track investigations, and verify repair outcomes"
      actions={
        <button
          onClick={() => setShowCreate(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>Report Incident</span>
        </button>
      }
    >
      {error && (
        <div className="mb-4 rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}
      {notice && (
        <div className="mb-4 rounded-md border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-200">
          {notice}
        </div>
      )}

      <div className="rounded-lg border border-white/[0.08] bg-[#12151a] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0f1217] text-slate-400 border-b border-white/[0.06]">
              <tr>
                <th className="px-4 py-2.5 font-medium">Incident ID</th>
                <th className="px-4 py-2.5 font-medium">Equipment</th>
                <th className="px-4 py-2.5 font-medium">Symptoms</th>
                <th className="px-4 py-2.5 font-medium">Severity</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Verification</th>
                <th className="px-4 py-2.5 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-400">
                    Loading incidents...
                  </td>
                </tr>
              ) : incidents.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-400">
                    No incidents recorded yet.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr key={inc.incident_id} className="hover:bg-white/[0.02]">
                    <td className="px-4 py-2.5 font-mono text-slate-200">
                      {inc.incident_id}
                    </td>
                    <td className="px-4 py-2.5 font-mono">
                      <Link
                        href={`/equipment/${inc.equipment_id}`}
                        className="text-sky-400 hover:underline"
                      >
                        {inc.equipment_id}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5 text-slate-300 max-w-xs truncate">
                      {inc.reported_symptoms.join(", ")}
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge label={inc.severity} />
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge label={inc.status} />
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge label={inc.verification_status} />
                    </td>
                    <td className="px-4 py-2.5 text-right space-x-2 whitespace-nowrap">
                      <Link
                        href={`/agent?equipment_id=${encodeURIComponent(
                          inc.equipment_id
                        )}&incident_id=${encodeURIComponent(inc.incident_id)}`}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-white/[0.1] text-slate-200 hover:bg-white/[0.04]"
                      >
                        <Bot className="w-3 h-3" />
                        <span>Investigate</span>
                      </Link>
                      {inc.status !== "Resolved" && (
                        <button
                          onClick={() => setResolving(inc)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 hover:bg-emerald-500/25"
                        >
                          <CheckCircle2 className="w-3 h-3" />
                          <span>Verify & Resolve</span>
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-lg border border-white/[0.1] bg-[#12151a] p-6 space-y-4">
            <h2 className="text-base font-semibold text-slate-100">
              Report Equipment Incident
            </h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">
                    Equipment
                  </label>
                  <select
                    value={createForm.equipment_id}
                    onChange={(e) =>
                      setCreateForm({ ...createForm, equipment_id: e.target.value })
                    }
                    className="w-full px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                  >
                    {equipment.map((eq) => (
                      <option key={eq.equipment_id} value={eq.equipment_id}>
                        {eq.equipment_id} — {eq.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">
                    Severity
                  </label>
                  <select
                    value={createForm.severity}
                    onChange={(e) =>
                      setCreateForm({
                        ...createForm,
                        severity: e.target.value as IncidentSeverity,
                      })
                    }
                    className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical</option>
                  </select>
                </div>
              </div>
              <input
                required
                placeholder="Symptoms (comma-separated, e.g. Temperature fluctuations after defrost)"
                value={createForm.symptoms}
                onChange={(e) =>
                  setCreateForm({ ...createForm, symptoms: e.target.value })
                }
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <textarea
                required
                rows={3}
                placeholder="Detailed incident description"
                value={createForm.description}
                onChange={(e) =>
                  setCreateForm({ ...createForm, description: e.target.value })
                }
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="px-3 py-1.5 rounded-md border border-white/[0.1] text-xs text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-md bg-slate-100 text-slate-950 text-xs font-medium"
                >
                  Submit Incident
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {resolving && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-lg border border-white/[0.1] bg-[#12151a] p-6 space-y-4">
            <h2 className="text-base font-semibold text-slate-100">
              Record Outcome & Retain to Hindsight ({resolving.incident_id})
            </h2>
            <form onSubmit={handleResolve} className="space-y-3">
              <input
                required
                placeholder="Intervention performed (e.g. Cleared blocked condensate drain line)"
                value={resolveForm.intervention_performed}
                onChange={(e) =>
                  setResolveForm({
                    ...resolveForm,
                    intervention_performed: e.target.value,
                  })
                }
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <textarea
                required
                rows={3}
                placeholder="Verified resolution summary"
                value={resolveForm.resolution_summary}
                onChange={(e) =>
                  setResolveForm({
                    ...resolveForm,
                    resolution_summary: e.target.value,
                  })
                }
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <div className="grid grid-cols-2 gap-3">
                <select
                  value={resolveForm.outcome_succeeded ? "true" : "false"}
                  onChange={(e) => {
                    const ok = e.target.value === "true";
                    setResolveForm({
                      ...resolveForm,
                      outcome_succeeded: ok,
                      verification_status: ok
                        ? "Verified Success"
                        : "Verified Failed",
                    });
                  }}
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                >
                  <option value="true">Outcome: Succeeded</option>
                  <option value="false">Outcome: Failed / Recurred</option>
                </select>
                <select
                  value={resolveForm.verification_status}
                  onChange={(e) =>
                    setResolveForm({
                      ...resolveForm,
                      verification_status: e.target.value as VerificationStatus,
                    })
                  }
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                >
                  <option value="Verified Success">Verified Success</option>
                  <option value="Verified Failed">Verified Failed</option>
                  <option value="Pending Follow-up">Pending Follow-up</option>
                  <option value="Unverified">Unverified</option>
                </select>
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={resolveForm.retain_to_hindsight}
                  onChange={(e) =>
                    setResolveForm({
                      ...resolveForm,
                      retain_to_hindsight: e.target.checked,
                    })
                  }
                />
                <span>Retain verified outcome in Hindsight persistent memory</span>
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setResolving(null)}
                  className="px-3 py-1.5 rounded-md border border-white/[0.1] text-xs text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-md bg-slate-100 text-slate-950 text-xs font-medium"
                >
                  Save & Retain
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
