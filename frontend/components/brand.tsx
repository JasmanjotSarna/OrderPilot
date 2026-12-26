"use client";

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
  const fill =
    variant === "light"
      ? "#FFFFFF"
      : variant === "mono"
        ? "none"
        : "#245BFF";
  const stroke = variant === "mono" ? "#101828" : variant === "light" ? "#FFFFFF" : "#245BFF";
  const check = variant === "light" || variant === "mono" ? "#101828" : "#FFFFFF";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <path d="M4 9Q4 4 9 4H25L36 15V31Q36 36 31 36H9Q4 36 4 31Z"
        fill={fill}
        stroke={stroke}
        strokeWidth="2.2"
        className={animated ? "op-circle-draw" : ""}
      />
      <path
        d="M10 21L16 27L32 11M22 11H32V21"
        stroke={check}
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className={animated ? "op-check-sweep" : ""}
      />
    </svg>
  );
}

export function OrderPilotLogo({
  dark = false,
  size = 28,
}: {
  dark?: boolean;
  size?: number;
}) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <OrderPilotMark size={size} variant={dark ? "light" : "brand"} />
      <span
        className={`font-bold tracking-tight text-lg ${dark ? "text-white" : "text-[#101828]"}`}
      >
        OrderPilot
      </span>
    </span>
  );
}

export function OrderPilotLoader({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="inline-flex items-center gap-2.5 text-sm text-[#526071]" role="status">
      <OrderPilotMark size={24} variant="brand" animated />
      <span>{label}</span>
    </div>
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
      ? "#C73535"
      : state === "guiding"
        ? "#087A55"
        : state === "processing"
          ? "#245BFF"
          : state === "listening"
            ? "#1746D8"
            : "#245BFF";

  return (
    <span
      className="relative inline-flex items-center justify-center shrink-0"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      <svg width={size} height={size} viewBox="0 0 40 40" fill="none">
        <path d="M4 9Q4 4 9 4H25L36 15V31Q36 36 31 36H9Q4 36 4 31Z" fill={ring} />
        <path
          d="M10 21L16 27L32 11M22 11H32V21"
          stroke="#FFFFFF"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
          className={state === "processing" ? "animate-pulse" : ""}
        />
      </svg>
      {(state === "listening" || state === "guiding") && (
        <span
          className={`absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-white ${
            state === "guiding" ? "bg-[#087A55]" : "bg-[#245BFF] animate-pulse"
          }`}
        />
      )}
    </span>
  );
}
