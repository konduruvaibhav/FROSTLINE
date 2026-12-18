"use client";

import React, { useId } from "react";

export type FrostlineLogoVariant = "primary" | "compact" | "icon";
export type FrostlineLogoSize = "xs" | "sm" | "md" | "lg" | "xl";
export type FrostlineLogoTheme = "dark" | "light";

interface FrostlineLogoProps {
  variant?: FrostlineLogoVariant;
  size?: FrostlineLogoSize;
  theme?: FrostlineLogoTheme;
  animated?: boolean;
  className?: string;
}

const SIZE_MAP: Record<
  FrostlineLogoSize,
  {
    icon: number;
    gap: string;
    wordmark: string;
    tagline: string;
  }
> = {
  xs: {
    icon: 22,
    gap: "gap-2",
    wordmark: "text-xs tracking-[0.16em]",
    tagline: "text-[8px] tracking-[0.2em]",
  },
  sm: {
    icon: 28,
    gap: "gap-2.5",
    wordmark: "text-sm tracking-[0.15em]",
    tagline: "text-[9px] tracking-[0.2em]",
  },
  md: {
    icon: 36,
    gap: "gap-3",
    wordmark: "text-base tracking-[0.16em]",
    tagline: "text-[10px] tracking-[0.22em]",
  },
  lg: {
    icon: 48,
    gap: "gap-3.5",
    wordmark: "text-2xl tracking-[0.16em]",
    tagline: "text-[10px] tracking-[0.24em]",
  },
  xl: {
    icon: 64,
    gap: "gap-4",
    wordmark: "text-3xl tracking-[0.18em]",
    tagline: "text-[11px] tracking-[0.26em]",
  },
};

/**
 * Official FROSTLINE brand mark (Concept 6):
 * Layered ribbon-folded geometric F in deep/electric/ice-cyan blue with
 * upper-left dispersing digital pixel fragments.
 */
export function FrostlineLogo({
  variant = "compact",
  size = "md",
  theme = "dark",
  animated = false,
  className = "",
}: FrostlineLogoProps) {
  const uid = useId().replace(/:/g, "");
  const dims = SIZE_MAP[size];

  const topGradId = `fl-top-${uid}`;
  const midGradId = `fl-mid-${uid}`;
  const bladeGradId = `fl-blade-${uid}`;
  const shimmerGradId = `fl-shimmer-${uid}`;

  const isDark = theme === "dark";
  const wordmarkColor = isDark ? "text-white" : "text-[#020D20]";
  const taglineColor = isDark ? "text-[#18C8F5]/90" : "text-[#087FF5]";

  return (
    <div
      className={`group inline-flex items-center ${dims.gap} select-none ${className}`}
      role="img"
      aria-label="FROSTLINE — Analyze, Understand, Foresee"
    >
      {/* Geometric F Symbol */}
      <div
        className={`relative shrink-0 transition-transform duration-300 ease-out group-hover:scale-[1.03] ${
          isDark && animated
            ? "drop-shadow-[0_0_14px_rgba(24,200,245,0.24)]"
            : isDark
            ? "drop-shadow-[0_0_8px_rgba(8,127,245,0.18)]"
            : ""
        }`}
        style={{ width: dims.icon, height: dims.icon }}
      >
        <svg
          viewBox="0 0 64 64"
          width={dims.icon}
          height={dims.icon}
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
          className="w-full h-full overflow-visible"
        >
          <title>FROSTLINE Geometric F Logo</title>
          <defs>
            <linearGradient
              id={topGradId}
              x1="21"
              y1="6"
              x2="58"
              y2="18"
              gradientUnits="userSpaceOnUse"
            >
              <stop offset="0%" stopColor="#18C8F5" />
              <stop offset="65%" stopColor="#087FF5" />
              <stop offset="100%" stopColor="#0755C9" />
            </linearGradient>

            <linearGradient
              id={midGradId}
              x1="14"
              y1="23"
              x2="49"
              y2="37"
              gradientUnits="userSpaceOnUse"
            >
              <stop offset="0%" stopColor="#18C8F5" />
              <stop offset="48%" stopColor="#087FF5" />
              <stop offset="100%" stopColor="#0755C9" />
            </linearGradient>

            <linearGradient
              id={bladeGradId}
              x1="14"
              y1="40"
              x2="28"
              y2="60"
              gradientUnits="userSpaceOnUse"
            >
              <stop offset="0%" stopColor="#087FF5" />
              <stop offset="100%" stopColor="#0755C9" />
            </linearGradient>

            <linearGradient
              id={shimmerGradId}
              x1="0%"
              y1="0%"
              x2="100%"
              y2="100%"
            >
              <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0" />
              <stop offset="50%" stopColor="#18C8F5" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#FFFFFF" stopOpacity="0" />
            </linearGradient>
          </defs>

          {/* Upper-left dispersing pixel fragments */}
          <g>
            <rect
              x="10.5"
              y="6"
              width="4.2"
              height="4.2"
              rx="0.6"
              fill="#18C8F5"
              className={
                animated
                  ? "frostline-pixel-1"
                  : "transition-transform duration-300 group-hover:-translate-x-0.5 group-hover:-translate-y-0.5"
              }
            />
            <rect
              x="17.5"
              y="6"
              width="4.2"
              height="4.2"
              rx="0.6"
              fill="#18C8F5"
              fillOpacity="0.9"
              className={
                animated
                  ? "frostline-pixel-2"
                  : "transition-transform duration-300 group-hover:-translate-y-0.5"
              }
            />
            <rect
              x="6"
              y="13"
              width="4.2"
              height="4.2"
              rx="0.6"
              fill="#087FF5"
              className={
                animated
                  ? "frostline-pixel-3"
                  : "transition-transform duration-300 group-hover:-translate-x-0.5"
              }
            />
            <rect
              x="13"
              y="12.5"
              width="5"
              height="5"
              rx="0.6"
              fill="#087FF5"
              className={animated ? "frostline-pixel-4" : ""}
            />
            <rect
              x="10.5"
              y="20"
              width="4"
              height="4"
              rx="0.6"
              fill="#087FF5"
              fillOpacity="0.92"
              className={animated ? "frostline-pixel-5" : ""}
            />
            <rect
              x="17.5"
              y="18.2"
              width="4.6"
              height="4.6"
              rx="0.6"
              fill="#18C8F5"
              className={animated ? "frostline-pixel-2" : ""}
            />
          </g>

          {/* 1. Top angled ribbon bar */}
          <path
            d="M23 6H57L49.5 15.5C48 17.4 45.8 18.2 43.2 18.2H23V6Z"
            fill={`url(#${topGradId})`}
          />

          {/* 2. Deep blue fold shadow under top bar */}
          <polygon points="23,18.2 31,18.2 23,25.5" fill="#0755C9" />

          {/* 3. Middle folded ribbon arm */}
          <path
            d="M14 33.5C14 27 18.5 23 24.8 23H48.5L41.5 32.5C40 34.5 37.8 35.3 35.2 35.3H24.5L14 45V33.5Z"
            fill={`url(#${midGradId})`}
          />

          {/* 4. Upper stem shadow fold */}
          <polygon points="14,34 24.5,35.3 24.5,40.8 14,50" fill="#0755C9" />

          {/* 5. Ice-cyan inner diagonal highlight */}
          <polygon points="18,44 27.5,35.8 27.5,41 18,49.2" fill="#18C8F5" />

          {/* 6. Lower detached diagonal blade */}
          <polygon points="14,52.5 27.8,40 27.8,47.5 14,60" fill={`url(#${bladeGradId})`} />

          {/* 7. Subtle gradient shimmer overlay */}
          {animated && (
            <path
              d="M23 6H57L49.5 15.5C48 17.4 45.8 18.2 43.2 18.2H23V6ZM14 33.5C14 27 18.5 23 24.8 23H48.5L41.5 32.5C40 34.5 37.8 35.3 35.2 35.3H24.5L14 45V33.5Z"
              fill={`url(#${shimmerGradId})`}
              className="frostline-shimmer-overlay pointer-events-none"
            />
          )}
        </svg>
      </div>

      {/* Wordmark & Tagline */}
      {variant !== "icon" && (
        <div className="min-w-0 flex flex-col justify-center">
          <span
            className={`font-bold leading-none ${dims.wordmark} ${wordmarkColor} transition-colors duration-200`}
          >
            FROSTLINE
          </span>
          {variant === "primary" && (
            <span
              className={`mt-1.5 font-semibold uppercase leading-none whitespace-nowrap ${dims.tagline} ${taglineColor}`}
            >
              ANALYZE • UNDERSTAND • FORESEE
            </span>
          )}
        </div>
      )}
    </div>
  );
}
