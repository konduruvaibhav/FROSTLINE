"use client";

import React from "react";
import { FrostlineLogo } from "@/components/FrostlineLogo";

interface FrostlineSplashProps {
  message?: string;
}

/**
 * Full-screen branded loading and application splash screen.
 */
export function FrostlineSplash({
  message = "Initializing intelligence workspace...",
}: FrostlineSplashProps) {
  return (
    <div className="min-h-screen bg-[#020D20] relative overflow-hidden flex flex-col items-center justify-center p-6">
      {/* Restrained radial ambient glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute w-80 h-80 rounded-full bg-[#087FF5]/10 blur-3xl frostline-ambient-glow"
      />

      <div className="relative z-10 flex flex-col items-center gap-6 text-center">
        <FrostlineLogo variant="primary" size="xl" theme="dark" animated />

        <div className="flex flex-col items-center gap-2.5">
          <div className="w-44 h-[2px] rounded-full bg-white/[0.08] overflow-hidden">
            <div className="h-full w-1/2 rounded-full bg-gradient-to-r from-[#0755C9] via-[#087FF5] to-[#18C8F5] frostline-loading-bar" />
          </div>
          <p className="text-xs font-mono text-slate-400 tracking-wide">
            {message}
          </p>
        </div>
      </div>
    </div>
  );
}
