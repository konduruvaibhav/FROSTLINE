"use client";

import React from "react";
import { ArrowRight, CheckCircle2 } from "lucide-react";

const STAGES = [
  "New Incident",
  "Incident Understanding",
  "Hindsight Recall",
  "Evidence Analysis",
  "AI Recommendation",
  "Technician Investigation",
  "Technician Feedback",
  "Outcome Verification",
  "Hindsight Retain",
  "Improved Recall",
];

export function LearningLoopDiagram({
  activeStage = 9,
}: {
  activeStage?: number;
}) {
  return (
    <div className="rounded-lg border border-white/[0.08] bg-[#12151a] p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-medium text-slate-200">
          Closed-Loop Operational Learning Pipeline
        </h3>
        <span className="text-xs font-mono text-slate-400">
          Hindsight Retain & Recall Cycle
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        {STAGES.map((stage, idx) => {
          const isCompleted = idx < activeStage;
          const isCurrent = idx === activeStage;
          return (
            <React.Fragment key={stage}>
              <div
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded text-xs border ${
                  isCurrent
                    ? "bg-sky-500/15 border-sky-400/40 text-sky-200 font-medium"
                    : isCompleted
                    ? "bg-emerald-500/10 border-emerald-500/25 text-emerald-200"
                    : "bg-[#181c23] border-white/[0.07] text-slate-400"
                }`}
              >
                {isCompleted && (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                )}
                <span>{stage}</span>
              </div>
              {idx < STAGES.length - 1 && (
                <ArrowRight className="w-3.5 h-3.5 text-slate-600 shrink-0" />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
