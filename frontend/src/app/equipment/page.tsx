"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Search } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type { EquipmentRecord, EquipmentStatus } from "@/lib/types";

export default function EquipmentPage() {
  const [items, setItems] = useState<EquipmentRecord[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({
    equipment_id: "",
    name: "",
    category: "Commercial Refrigeration",
    manufacturer: "",
    model: "",
    serial_number: "",
    location: "",
    operating_environment: "",
    status: "Operational" as EquipmentStatus,
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const qs = search ? `?search=${encodeURIComponent(search)}` : "";
      const res = await apiRequest<EquipmentRecord[]>(`/api/equipment${qs}`);
      setItems(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load equipment");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest<EquipmentRecord>("/api/equipment", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          installation_date: new Date().toISOString(),
        }),
      });
      setShowCreate(false);
      setForm({
        equipment_id: "",
        name: "",
        category: "Commercial Refrigeration",
        manufacturer: "",
        model: "",
        serial_number: "",
        location: "",
        operating_environment: "",
        status: "Operational",
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register equipment");
    }
  };

  return (
    <AppShell
      title="Equipment Intelligence"
      subtitle="Registered industrial assets, operating status, and incident counts"
      actions={
        <button
          onClick={() => setShowCreate(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>Register Equipment</span>
        </button>
      }
    >
      <div className="space-y-4">
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by ID, name, or location"
            className="w-full pl-9 pr-3 py-2 text-xs rounded-md bg-[#12151a] border border-white/[0.1] text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-sky-400/60"
          />
        </div>

        {error && (
          <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        <div className="rounded-lg border border-white/[0.08] bg-[#12151a] overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#0f1217] text-slate-400 border-b border-white/[0.06]">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Equipment ID</th>
                  <th className="px-4 py-2.5 font-medium">Name</th>
                  <th className="px-4 py-2.5 font-medium">Category</th>
                  <th className="px-4 py-2.5 font-medium">Location</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium text-right">Incidents</th>
                  <th className="px-4 py-2.5 font-medium text-right">Repeats</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-6 text-center text-slate-400">
                      Loading equipment registry...
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-6 text-center text-slate-400">
                      No matching equipment found.
                    </td>
                  </tr>
                ) : (
                  items.map((eq) => (
                    <tr key={eq.equipment_id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-2.5 font-mono">
                        <Link
                          href={`/equipment/${eq.equipment_id}`}
                          className="text-sky-400 hover:underline font-medium"
                        >
                          {eq.equipment_id}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 text-slate-200">{eq.name}</td>
                      <td className="px-4 py-2.5 text-slate-400">{eq.category}</td>
                      <td className="px-4 py-2.5 text-slate-400">{eq.location}</td>
                      <td className="px-4 py-2.5">
                        <StatusBadge label={eq.status} />
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-slate-200">
                        {eq.incident_count}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-amber-300">
                        {eq.repeat_incident_count}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-lg border border-white/[0.1] bg-[#12151a] p-6 space-y-4">
            <h2 className="text-base font-semibold text-slate-100">
              Register New Equipment
            </h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Equipment ID (e.g. CR-104)"
                  value={form.equipment_id}
                  onChange={(e) =>
                    setForm({ ...form, equipment_id: e.target.value })
                  }
                  className="px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <input
                  required
                  placeholder="Category"
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
              </div>
              <input
                required
                placeholder="Equipment Name"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
              />
              <div className="grid grid-cols-3 gap-3">
                <input
                  required
                  placeholder="Manufacturer"
                  value={form.manufacturer}
                  onChange={(e) =>
                    setForm({ ...form, manufacturer: e.target.value })
                  }
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <input
                  required
                  placeholder="Model"
                  value={form.model}
                  onChange={(e) => setForm({ ...form, model: e.target.value })}
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <input
                  required
                  placeholder="Serial Number"
                  value={form.serial_number}
                  onChange={(e) =>
                    setForm({ ...form, serial_number: e.target.value })
                  }
                  className="px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Location"
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
                <input
                  required
                  placeholder="Operating Environment"
                  value={form.operating_environment}
                  onChange={(e) =>
                    setForm({ ...form, operating_environment: e.target.value })
                  }
                  className="px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
                />
              </div>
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
                  Save Equipment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
