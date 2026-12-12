import React from "react";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const TopBadgeBar: React.FC<{
  leftPill: string;
  rightPill: string;
  accentColor?: string;
  opacity?: number;
}> = ({ leftPill, rightPill, accentColor = COLORS.amber, opacity = 1 }) => {
  return (
    <div
      style={{
        position: "absolute",
        top: 34,
        left: 52,
        right: 52,
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        opacity,
        pointerEvents: "none",
        zIndex: 30,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          background: "rgba(9, 15, 31, 0.82)",
          backdropFilter: "blur(10px)",
          border: `1px solid ${COLORS.cardBorder}`,
          borderRadius: 999,
          padding: "10px 22px",
        }}
      >
        <span
          style={{
            width: 11,
            height: 11,
            borderRadius: "50%",
            background: accentColor,
            boxShadow: `0 0 12px ${accentColor}`,
          }}
        />
        <span
          style={{
            color: COLORS.white,
            fontFamily: FONT_SANS,
            fontSize: 18,
            fontWeight: 700,
            letterSpacing: "0.04em",
          }}
        >
          {leftPill}
        </span>
      </div>

      <div
        style={{
          background: "rgba(9, 15, 31, 0.82)",
          backdropFilter: "blur(10px)",
          border: `1px solid ${COLORS.cardBorder}`,
          borderRadius: 999,
          padding: "10px 22px",
          color: COLORS.slate300,
          fontFamily: FONT_MONO,
          fontSize: 16,
          fontWeight: 600,
        }}
      >
        {rightPill}
      </div>
    </div>
  );
};

export const KpiStatCard: React.FC<{
  value: string;
  label: string;
  sublabel: string;
  accent: string;
  progress: number;
  ringPct?: number;
}> = ({ value, label, sublabel, accent, progress, ringPct }) => {
  const clamped = Math.max(0, Math.min(1, progress));
  const y = (1 - clamped) * 28;
  const r = 34;
  const c = 2 * Math.PI * r;
  const pct = (ringPct ?? 75) / 100;

  return (
    <div
      style={{
        opacity: clamped,
        transform: `translateY(${y}px)`,
        background: "rgba(8, 13, 27, 0.86)",
        backdropFilter: "blur(14px)",
        border: `1.5px solid ${accent}55`,
        borderRadius: 20,
        padding: "24px 28px",
        display: "flex",
        alignItems: "center",
        gap: 22,
        minWidth: 0,
        boxSizing: "border-box",
        boxShadow: `0 20px 50px rgba(0, 0, 0, 0.55), 0 0 28px ${accent}22`,
      }}
    >
      {ringPct !== undefined && (
        <svg width="86" height="86" viewBox="0 0 86 86">
          <circle cx="43" cy="43" r={r} fill="none" stroke="rgba(148,163,184,0.18)" strokeWidth="8" />
          <circle
            cx="43"
            cy="43"
            r={r}
            fill="none"
            stroke={accent}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={`${c * pct * clamped} ${c}`}
            transform="rotate(-90 43 43)"
          />
        </svg>
      )}
      <div>
        <div
          style={{
            color: accent,
            fontFamily: FONT_SANS,
            fontSize: 44,
            fontWeight: 900,
            lineHeight: 1.05,
          }}
        >
          {value}
        </div>
        <div
          style={{
            color: COLORS.white,
            fontFamily: FONT_SANS,
            fontSize: 19,
            fontWeight: 700,
            marginTop: 4,
          }}
        >
          {label}
        </div>
        <div
          style={{
            color: COLORS.slate400,
            fontFamily: FONT_MONO,
            fontSize: 13.5,
            marginTop: 4,
          }}
        >
          {sublabel}
        </div>
      </div>
    </div>
  );
};
