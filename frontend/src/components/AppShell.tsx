"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  AlertTriangle,
  BarChart3,
  Bot,
  Brain,
  Cpu,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Repeat,
  Settings,
  X,
} from "lucide-react";
import { FrostlineLogo } from "@/components/FrostlineLogo";
import { FrostlineSplash } from "@/components/FrostlineSplash";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { HealthStatus } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/equipment", label: "Equipment", icon: Cpu },
  { href: "/incidents", label: "Incidents", icon: AlertTriangle },
  { href: "/agent", label: "AI Agent", icon: Bot },
  { href: "/repeat-failure", label: "Repeat-Failure", icon: Repeat },
  { href: "/memory", label: "Memory Explorer", icon: Brain },
  { href: "/demo", label: "Memory Comparison", icon: GitCompare },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    apiRequest<HealthStatus>("/api/health")
      .then(setHealth)
      .catch(() => setHealth(null));
  }, [pathname]);

  if (loading || !user) {
    return <FrostlineSplash message="Verifying FROSTLINE session..." />;
  }

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  const statusDot = (state?: string) => {
    if (state === "healthy" || state === "configured") return "bg-emerald-400";
    if (state === "unconfigured") return "bg-amber-400";
    return "bg-rose-400";
  };

  return (
    <div className="min-h-screen bg-[#0b0d10] text-slate-100 flex">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 bg-[#020D20]/95 border-r border-white/[0.08] flex flex-col transition-all duration-200 lg:static lg:translate-x-0 ${
          sidebarCollapsed ? "lg:w-[72px]" : "w-60"
        } ${mobileOpen ? "translate-x-0 w-60" : "-translate-x-full"}`}
      >
        <div
          className={`h-14 flex items-center border-b border-white/[0.08] ${
            sidebarCollapsed ? "px-3 justify-center lg:justify-between" : "px-4 justify-between"
          }`}
        >
          <Link
            href="/dashboard"
            className="flex items-center min-w-0"
            aria-label="FROSTLINE Dashboard"
          >
            {sidebarCollapsed ? (
              <FrostlineLogo variant="icon" size="sm" theme="dark" />
            ) : (
              <FrostlineLogo variant="compact" size="sm" theme="dark" />
            )}
          </Link>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setSidebarCollapsed((prev) => !prev)}
              className="hidden lg:inline-flex p-1 rounded text-slate-400 hover:text-slate-100 hover:bg-white/[0.06] transition-colors"
              aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {sidebarCollapsed ? (
                <PanelLeftOpen className="w-4 h-4" strokeWidth={1.5} />
              ) : (
                <PanelLeftClose className="w-4 h-4" strokeWidth={1.5} />
              )}
            </button>
            <button
              onClick={() => setMobileOpen(false)}
              className="lg:hidden text-slate-400 hover:text-slate-200"
              aria-label="Close navigation"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                title={sidebarCollapsed ? item.label : undefined}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-md text-sm transition-colors ${
                  sidebarCollapsed ? "lg:justify-center lg:px-2" : ""
                } ${
                  active
                    ? "bg-[#087FF5]/15 text-white font-medium border border-[#18C8F5]/25"
                    : "text-slate-400 hover:text-slate-200 hover:bg-white/[0.04]"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                {!sidebarCollapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* System Status Panel */}
        <div className="p-3 border-t border-white/[0.08] space-y-2">
          {!sidebarCollapsed && (
            <>
              <div className="text-[11px] font-medium text-slate-400 px-1">
                System Telemetry
              </div>
              <div className="grid grid-cols-2 gap-1.5 text-[11px] font-mono px-1">
                <div className="flex items-center gap-1.5 text-slate-300">
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${statusDot(
                      health?.backend.status
                    )}`}
                  />
                  <span>API</span>
                </div>
                <div className="flex items-center gap-1.5 text-slate-300">
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${statusDot(
                      health?.mongodb.status
                    )}`}
                  />
                  <span>MongoDB</span>
                </div>
                <div className="flex items-center gap-1.5 text-slate-300">
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${statusDot(
                      health?.groq.status
                    )}`}
                  />
                  <span>Groq</span>
                </div>
                <div className="flex items-center gap-1.5 text-slate-300">
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${statusDot(
                      health?.hindsight.status
                    )}`}
                  />
                  <span>Hindsight</span>
                </div>
              </div>
            </>
          )}

          <div
            className={`pt-2 border-t border-white/[0.06] flex items-center px-1 ${
              sidebarCollapsed ? "justify-center" : "justify-between"
            }`}
          >
            {!sidebarCollapsed && (
              <div className="min-w-0">
                <div className="text-xs font-medium text-slate-200 truncate">
                  {user.name}
                </div>
                <div className="text-[11px] text-slate-500 truncate">
                  {user.role}
                </div>
              </div>
            )}
            <button
              onClick={handleLogout}
              className="p-1.5 rounded text-slate-400 hover:text-slate-100 hover:bg-white/[0.05]"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut className="w-4 h-4" strokeWidth={1.5} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-14 px-4 sm:px-6 border-b border-white/[0.08] bg-[#020D20]/80 backdrop-blur-sm flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded text-slate-400 hover:text-slate-200 hover:bg-white/[0.05]"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <Link href="/dashboard" className="lg:hidden shrink-0" aria-label="FROSTLINE Home">
              <FrostlineLogo variant="icon" size="xs" theme="dark" />
            </Link>
            <div className="min-w-0">
              <h1 className="text-base font-semibold text-slate-100 truncate">
                {title}
              </h1>
              {subtitle && (
                <p className="text-xs text-slate-400 truncate">{subtitle}</p>
              )}
            </div>
          </div>
          {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {children}
        </main>

        <footer className="border-t border-white/[0.06] bg-[#020D20]/50 px-4 sm:px-6 py-3">
          <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-slate-500">
            <FrostlineLogo variant="compact" size="xs" theme="dark" />
            <span className="font-mono tracking-[0.18em] text-[#18C8F5]/70 uppercase">
              ANALYZE • UNDERSTAND • FORESEE
            </span>
          </div>
        </footer>
      </div>
    </div>
  );
}
