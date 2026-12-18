"use client";

import React from "react";

const TONES: Record<string, string> = {
  Operational: "bg-emerald-500/10 text-emerald-300 border-emerald-500/25",
  Resolved: "bg-emerald-500/10 text-emerald-300 border-emerald-500/25",
  "Verified Success": "bg-emerald-500/10 text-emerald-300 border-emerald-500/25",
  Degraded: "bg-amber-500/10 text-amber-300 border-amber-500/25",
  "Under Maintenance": "bg-amber-500/10 text-amber-300 border-amber-500/25",
  "Under Investigation": "bg-sky-500/10 text-sky-300 border-sky-500/25",
  "Awaiting Technician Feedback": "bg-amber-500/10 text-amber-300 border-amber-500/25",
  "Pending Follow-up": "bg-amber-500/10 text-amber-300 border-amber-500/25",
  Reported: "bg-slate-500/15 text-slate-200 border-slate-500/30",
  Reopened: "bg-rose-500/10 text-rose-300 border-rose-500/25",
  Offline: "bg-rose-500/10 text-rose-300 border-rose-500/25",
  "Verified Failed": "bg-rose-500/10 text-rose-300 border-rose-500/25",
  Critical: "bg-rose-500/10 text-rose-300 border-rose-500/25",
  High: "bg-amber-500/10 text-amber-300 border-amber-500/25",
  Medium: "bg-sky-500/10 text-sky-300 border-sky-500/25",
  Low: "bg-slate-500/15 text-slate-300 border-slate-500/25",
  Unverified: "bg-slate-500/15 text-slate-300 border-slate-500/25",
};

export function StatusBadge({ label }: { label: string }) {
  const cls =
    TONES[label] || "bg-slate-500/15 text-slate-300 border-slate-500/25";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${cls}`}
    >
      {label}
    </span>
  );
}
