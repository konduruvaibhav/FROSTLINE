"use client";

import React, { useState } from "react";
import { Brain, GitCompare, Play, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { LearningLoopDiagram } from "@/components/LearningLoopDiagram";
import { apiRequest } from "@/lib/api";
import type { MemoryComparisonResult } from "@/lib/types";

export default function DemoComparisonPage() {
  const [equipmentId, setEquipmentId] = useState("CR-104");
  const [symptoms, setSymptoms] = useState("Temperature fluctuations after defrost");
  const [description, setDescription] = useState(
    "Box temperature spiked +3.8C immediately after scheduled defrost termination."
  );
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MemoryComparisonResult | null>(null);

  const runComparison = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await apiRequest<MemoryComparisonResult>(
        "/api/agent/compare-memory",
        {
          method: "POST",
          body: JSON.stringify({
            equipment_id: equipmentId,
            symptoms: symptoms
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
            description,
          }),
        }
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppShell
      title="Before-Memory vs After-Memory Demonstration"
      subtitle="Live dual-path execution comparing a stateless LLM against Hindsight-grounded FROSTLINE"
    >
      <div className="space-y-6">
        <LearningLoopDiagram activeStage={result ? 9 : 2} />

        <form
          onSubmit={runComparison}
          className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4 space-y-3"
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              required
              value={equipmentId}
              onChange={(e) => setEquipmentId(e.target.value)}
              placeholder="Equipment ID (e.g. CR-104)"
              className="px-3 py-2 text-xs font-mono rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
            />
            <input
              required
              value={symptoms}
              onChange={(e) => setSymptoms(e.target.value)}
              placeholder="Symptoms (comma-separated)"
              className="md:col-span-2 px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
            />
          </div>
          <textarea
            required
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3 py-2 text-xs rounded-md bg-[#0b0d10] border border-white/[0.1] text-slate-100"
          />
          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-slate-100 text-slate-950 text-xs font-medium hover:bg-white disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            <span>
              {running
                ? "Executing Scenario A & Scenario B..."
                : "Run Live Memory Comparison"}
            </span>
          </button>
        </form>

        {error && (
          <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {result && (
          <div className="space-y-4">
            <div className="rounded-lg border border-sky-500/25 bg-sky-500/5 p-4 space-y-1.5">
              <div className="text-xs font-semibold text-sky-300 flex items-center gap-1.5">
                <GitCompare className="w-4 h-4" />
                <span>Measured Execution Differences</span>
              </div>
              <ul className="text-xs text-slate-200 list-disc pl-4 space-y-1">
                {result.key_differences.map((d, i) => (
                  <li key={i}>{d}</li>
                ))}
              </ul>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Scenario A */}
              <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-white/[0.06] pb-3">
                  <div>
                    <div className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                      <ShieldAlert className="w-4 h-4 text-amber-400" />
                      <span>Scenario A: Without Historical Memory</span>
                    </div>
                    <div className="text-[11px] text-slate-500 font-mono">
                      Hindsight Recall: Disabled
                    </div>
                  </div>
                </div>
                <p className="text-xs text-slate-200 leading-relaxed whitespace-pre-line">
                  {result.without_memory.answer}
                </p>
                <div>
                  <div className="text-[11px] font-medium text-slate-400 mb-1">
                    Generic Recommended Checks
                  </div>
                  <ul className="text-xs text-slate-300 list-disc pl-4 space-y-1">
                    {result.without_memory.recommended_checks.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Scenario B */}
              <div className="rounded-lg border border-sky-500/30 bg-[#12151a] p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-white/[0.06] pb-3">
                  <div>
                    <div className="text-xs font-semibold text-sky-300 flex items-center gap-1.5">
                      <Brain className="w-4 h-4 text-sky-400" />
                      <span>Scenario B: With Hindsight Persistent Memory</span>
                    </div>
                    <div className="text-[11px] text-slate-400 font-mono">
                      Recalled Memories: {result.with_memory.recalled_memories.length}
                    </div>
                  </div>
                </div>
                <p className="text-xs text-slate-100 leading-relaxed whitespace-pre-line">
                  {result.with_memory.answer}
                </p>
                {result.with_memory.failed_interventions_noted.length > 0 && (
                  <div>
                    <div className="text-[11px] font-medium text-rose-300 mb-1">
                      Failed Interventions Avoided
                    </div>
                    <ul className="text-xs text-rose-200 list-disc pl-4 space-y-1">
                      {result.with_memory.failed_interventions_noted.map(
                        (f, i) => (
                          <li key={i}>{f}</li>
                        )
                      )}
                    </ul>
                  </div>
                )}
                {result.with_memory.successful_interventions_noted.length > 0 && (
                  <div>
                    <div className="text-[11px] font-medium text-emerald-300 mb-1">
                      Verified Historical Fixes Referenced
                    </div>
                    <ul className="text-xs text-emerald-200 list-disc pl-4 space-y-1">
                      {result.with_memory.successful_interventions_noted.map(
                        (s, i) => (
                          <li key={i}>{s}</li>
                        )
                      )}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
