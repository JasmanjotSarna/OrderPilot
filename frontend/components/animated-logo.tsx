"use client";

export function AnimatedLogo({
  size = 32,
  dark = false,
  showWordmark = true,
  animate = true,
}: {
  size?: number;
  dark?: boolean;
  showWordmark?: boolean;
  animate?: boolean;
}) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className={animate ? "op-logo-settle" : ""}
      >
        <circle
          cx="20"
          cy="20"
          r="17"
          fill="#245BFF"
          stroke="#245BFF"
          strokeWidth="2"
          className={animate ? "op-circle-draw" : ""}
        />
        <path
          d="M12.5 21.5L17.8 26.5L28.5 14"
          stroke="#FFFFFF"
          strokeWidth="3.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className={animate ? "op-check-sweep" : ""}
        />
      </svg>
      {showWordmark && (
        <span
          className={`font-bold tracking-tight text-lg ${
            dark ? "text-white" : "text-[#101828]"
          } ${animate ? "op-wordmark-reveal" : ""}`}
        >
          OrderPilot
        </span>
      )}
    </span>
  );
}
