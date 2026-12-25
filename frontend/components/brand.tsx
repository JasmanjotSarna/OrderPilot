"use client";
import { useEffect, useState } from "react";

export function OrderPilotMark({
  size = 28,
  variant = "brand",
  animated = false,
  className = "",
}: {
  size?: number;
  variant?: "brand" | "light" | "mono";
  animated?: boolean;
  className?: string;
}) {
  const bg =
    variant === "light"
      ? "#FFFFFF"
      : variant === "mono"
        ? "#0F172A"
        : "#2563EB";
  const fg = variant === "light" ? "#0F172A" : "#FFFFFF";
  const accent = variant === "light" ? "#2563EB" : "#93C5FD";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="9" fill={bg} />
      {/* Three incoming unstructured order lines converging into a precision flight-path */}
      <path
        d="M8 11.5H17.5"
        stroke={accent}
        strokeWidth="2.2"
        strokeLinecap="round"
        className={animated ? "op-line-1" : ""}
      />
      <path
        d="M8 18H15"
        stroke={accent}
        strokeWidth="2.2"
        strokeLinecap="round"
        className={animated ? "op-line-2" : ""}
      />
      <path
        d="M8 24.5H17.5"
        stroke={accent}
        strokeWidth="2.2"
        strokeLinecap="round"
        className={animated ? "op-line-3" : ""}
      />
      {/* Precision structured order chevron / path */}
      <path
        d="M19.5 10.5L28.5 18L19.5 25.5L22.2 18L19.5 10.5Z"
        fill={fg}
        className={animated ? "op-chevron" : ""}
      />
    </svg>
  );
}

export function OrderPilotLogo({
  dark = false,
  size = 28,
  showBadge = true,
}: {
  dark?: boolean;
  size?: number;
  showBadge?: boolean;
}) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <OrderPilotMark size={size} variant={dark ? "light" : "brand"} />
      <span
        className={`font-bold tracking-tight text-lg ${dark ? "text-white" : "text-slate-950"}`}
      >
        OrderPilot
      </span>
      {showBadge && (
        <span
          className={`text-[11px] font-semibold px-1.5 py-0.5 rounded ${
            dark
              ? "bg-blue-500/20 text-blue-200 border border-blue-400/30"
              : "bg-blue-50 text-blue-700 border border-blue-200/70"
          }`}
        >
          AI
        </span>
      )}
    </span>
  );
}

export type PilotState =
  | "idle"
  | "listening"
  | "processing"
  | "presenting"
  | "guiding"
  | "error";

export function PilotAvatar({
  state = "idle",
  size = 26,
}: {
  state?: PilotState;
  size?: number;
}) {
  const ring =
    state === "error"
      ? "#DC2626"
      : state === "guiding"
        ? "#16A34A"
        : state === "processing"
          ? "#2563EB"
          : state === "listening"
            ? "#0EA5E9"
            : "#1E293B";

  return (
    <span
      className="relative inline-flex items-center justify-center shrink-0"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
        <circle
          cx="16"
          cy="16"
          r="14"
          fill="#EFF6FF"
          stroke={ring}
          strokeWidth="1.75"
        />
        {/* 4-point geometric navigator compass */}
        <path
          d="M16 5.5L18.7 13.3L26.5 16L18.7 18.7L16 26.5L13.3 18.7L5.5 16L13.3 13.3L16 5.5Z"
          fill={ring}
          className={state === "processing" ? "animate-spin origin-center" : ""}
          style={state === "processing" ? { animationDuration: "2.2s" } : undefined}
        />
        <circle cx="16" cy="16" r="2.2" fill="#FFFFFF" />
      </svg>
      {(state === "listening" || state === "guiding") && (
        <span
          className={`absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-white ${
            state === "guiding" ? "bg-emerald-500" : "bg-sky-500 animate-pulse"
          }`}
        />
      )}
    </span>
  );
}

export function FirstVisitSplash() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    try {
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      if (sessionStorage.getItem("op_intro_seen")) return;
      sessionStorage.setItem("op_intro_seen", "1");
      const show = setTimeout(() => setVisible(true), 0);
      const hide = setTimeout(() => setVisible(false), 750);
      return () => {
        clearTimeout(show);
        clearTimeout(hide);
      };
    } catch {
      return;
    }
  }, []);

  if (!visible) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/95 flex flex-col items-center justify-center gap-4 transition-opacity duration-300"
      role="status"
      aria-label="Loading OrderPilot"
    >
      <OrderPilotMark size={52} variant="brand" animated />
      <div className="text-white font-semibold tracking-tight text-sm">
        OrderPilot AI
      </div>
      <button
        type="button"
        onClick={() => setVisible(false)}
        className="text-xs text-slate-400 hover:text-white mt-2"
      >
        Skip
      </button>
    </div>
  );
}
