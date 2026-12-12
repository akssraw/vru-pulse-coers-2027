import React from "react";
import { COLORS } from "../theme";

export interface ScooterRiderProps {
  x: number;
  y: number;
  scale?: number;
  /** Frame counter for wheel rotation & subtle suspension bob */
  frame: number;
  /** Speed factor for wheel spin */
  spinSpeed?: number;
  /** True = wears illuminated safety helmet; False = bare head */
  hasHelmet?: boolean;
  /** Spring 0..1 when helmet snaps onto head */
  helmetDrop?: number;
  /** Detection box label state */
  boxVariant?: "none" | "danger" | "safe";
  boxText?: string;
}

export const ScooterRider2D: React.FC<ScooterRiderProps> = ({
  x,
  y,
  scale = 1,
  frame,
  spinSpeed = 1,
  hasHelmet = false,
  helmetDrop = 1,
  boxVariant = "none",
  boxText,
}) => {
  const wheelAngle = (frame * 18 * spinSpeed) % 360;
  const bob = Math.sin(frame * 0.35 * (spinSpeed > 0 ? 1 : 0)) * 2.2;
  const hairFlutter = Math.sin(frame * 0.45) * 3;
  const helmetYOffset = (1 - Math.max(0, Math.min(1, helmetDrop))) * -48;

  const boxColor =
    boxVariant === "danger"
      ? COLORS.red
      : boxVariant === "safe"
      ? COLORS.emerald
      : "transparent";

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, -100%) scale(${scale})`,
        transformOrigin: "bottom center",
        pointerEvents: "none",
      }}
    >
      <svg width="260" height="230" viewBox="0 0 260 230" overflow="visible">
        <defs>
          <linearGradient id="scooterHeadlight" x1="0" y1="0.3" x2="1" y2="0.6">
            <stop offset="0%" stopColor="rgba(254, 249, 195, 0.72)" />
            <stop offset="65%" stopColor="rgba(254, 249, 195, 0.22)" />
            <stop offset="100%" stopColor="rgba(254, 249, 195, 0)" />
          </linearGradient>
        </defs>

        {/* Ground Contact Shadow */}
        <ellipse cx="130" cy="214" rx="84" ry="12" fill="rgba(0,0,0,0.58)" />

        {/* Subtle Forward Headlight Cone */}
        <polygon
          points="194,122 390,88 390,210 194,138"
          fill="url(#scooterHeadlight)"
          opacity="0.7"
        />

        {/* Animated Scooter + Rider Body */}
        <g transform={`translate(0, ${bob})`}>
          {/* Rear Wheel */}
          <g transform={`translate(74, 182) rotate(${wheelAngle})`}>
            <circle r="28" fill="#0F172A" stroke="#334155" strokeWidth="7" />
            <circle r="17" fill="none" stroke="#64748B" strokeWidth="2" />
            <line x1="-16" y1="0" x2="16" y2="0" stroke="#94A3B8" strokeWidth="2.5" />
            <line x1="0" y1="-16" x2="0" y2="16" stroke="#94A3B8" strokeWidth="2.5" />
            <circle r="5" fill="#CBD5E1" />
          </g>

          {/* Front Wheel */}
          <g transform={`translate(188, 182) rotate(${wheelAngle})`}>
            <circle r="28" fill="#0F172A" stroke="#334155" strokeWidth="7" />
            <circle r="17" fill="none" stroke="#64748B" strokeWidth="2" />
            <line x1="-16" y1="0" x2="16" y2="0" stroke="#94A3B8" strokeWidth="2.5" />
            <line x1="0" y1="-16" x2="0" y2="16" stroke="#94A3B8" strokeWidth="2.5" />
            <circle r="5" fill="#CBD5E1" />
          </g>

          {/* Rider Legs & Sneakers */}
          <path
            d="M114 118 L142 152 L134 178"
            fill="none"
            stroke="#1E3A5F"
            strokeWidth="18"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <ellipse cx="142" cy="182" rx="14" ry="7" fill="#E2E8F0" />

          {/* Scooter Chassis (3D shaded teal/slate body) */}
          <path
            d="M54 148 Q72 126 112 132 L138 162 L166 162 L176 122 L195 124 L182 174 L120 176 L62 162 Z"
            fill="#0EA5E9"
            stroke="#38BDF8"
            strokeWidth="2"
          />
          {/* Dark scooter deck & rear fender */}
          <path d="M52 155 Q74 138 106 146 L112 164 L54 164 Z" fill="#0369A1" />
          {/* Rear Taillight Glow */}
          <rect x="47" y="142" width="8" height="14" rx="3" fill="#EF4444" />
          {/* Seat */}
          <path d="M84 124 Q108 118 128 128 L120 138 L80 134 Z" fill="#1E293B" />

          {/* Front Fork & Handlebar Stem */}
          <line x1="176" y1="98" x2="188" y2="180" stroke="#CBD5E1" strokeWidth="7" strokeLinecap="round" />
          <path d="M164 96 L186 98 L178 110 Z" fill="#0F172A" />
          {/* Headlamp Bulb */}
          <circle cx="192" cy="126" r="7" fill="#FEF08A" />

          {/* Rider Torso / Jacket */}
          <path
            d="M96 76 Q116 70 128 84 L126 126 L92 124 Z"
            fill="#334155"
            stroke="#64748B"
            strokeWidth="1.5"
          />
          {/* High-Vis Jacket Accent Stripe */}
          <path d="M98 100 L125 100" stroke="#FBBF24" strokeWidth="4" />

          {/* Rider Reaching Arm */}
          <path
            d="M114 82 L144 100 L170 98"
            fill="none"
            stroke="#475569"
            strokeWidth="12"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="170" cy="98" r="6" fill="#F1C27D" />

          {/* Rider Neck & Head */}
          <rect x="108" y="64" width="12" height="14" rx="4" fill="#E0AC69" />
          <circle cx="117" cy="50" r="18" fill="#F1C27D" />

          {/* Eye / Brow */}
          <circle cx="127" cy="48" r="2.3" fill="#0F172A" />

          {/* Unhelmeted Hair vs. Safety Helmet */}
          {!hasHelmet ? (
            <path
              d={`M98 48 Q104 26 128 32 Q137 36 132 42 Q115 40 108 54 Q98 ${
                56 + hairFlutter
              } 94 50 Z`}
              fill="#0F172A"
            />
          ) : (
            <g transform={`translate(0, ${helmetYOffset})`}>
              {/* Protective Shell */}
              <path
                d="M96 52 C95 27 120 20 136 33 C142 39 141 55 132 60 L102 60 Z"
                fill="#F8FAFC"
                stroke="#10B981"
                strokeWidth="2.5"
              />
              {/* Visor Glass */}
              <path
                d="M122 39 L140 42 C141 49 138 53 125 53 Z"
                fill="#0284C7"
                opacity="0.85"
              />
              {/* Reflective Safety Stripe */}
              <path d="M99 44 Q114 34 128 36" fill="none" stroke="#F59E0B" strokeWidth="4" strokeLinecap="round" />
            </g>
          )}
        </g>

        {/* CV Detection Bounding Box + Label */}
        {boxVariant !== "none" && (
          <g>
            <rect
              x="44"
              y="18"
              width="174"
              height="198"
              rx="6"
              fill="none"
              stroke={boxColor}
              strokeWidth="3"
              strokeDasharray={boxVariant === "danger" ? "8 4" : undefined}
            />
            {/* Corner ticks */}
            <rect x="44" y="-12" width="174" height="28" rx="5" fill={boxColor} />
            <text
              x="131"
              y="7"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="13.5"
              fontWeight="800"
              fontFamily="Consolas, monospace"
            >
              {boxText || (boxVariant === "danger" ? "2W • NO HELMET" : "2W • HELMET OK")}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
};

export interface Pedestrian2DProps {
  x: number;
  y: number;
  scale?: number;
  frame: number;
  /** Walk speed (0 = stopped / frozen in place) */
  walkSpeed?: number;
  /** -1 walks left, +1 walks right */
  facing?: -1 | 1;
  /** 0..1 blinding glare silhouette darkening effect */
  maskedByGlare?: number;
  boxVariant?: "none" | "danger" | "safe" | "unknown";
  boxText?: string;
}

export const Pedestrian2D: React.FC<Pedestrian2DProps> = ({
  x,
  y,
  scale = 1,
  frame,
  walkSpeed = 1,
  facing = -1,
  maskedByGlare = 0,
  boxVariant = "none",
  boxText,
}) => {
  const phase = walkSpeed > 0 ? frame * 0.24 * walkSpeed : 0.2;
  const legSwing = Math.sin(phase) * (walkSpeed > 0 ? 22 : 0);
  const armSwing = Math.sin(phase + Math.PI) * (walkSpeed > 0 ? 20 : 0);
  const bob = Math.abs(Math.cos(phase)) * (walkSpeed > 0 ? -3.5 : 0);

  const boxColor =
    boxVariant === "danger"
      ? COLORS.red
      : boxVariant === "safe"
      ? COLORS.emerald
      : boxVariant === "unknown"
      ? COLORS.amber
      : "transparent";

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, -100%) scale(${scale})`,
        transformOrigin: "bottom center",
        pointerEvents: "none",
      }}
    >
      <svg width="130" height="215" viewBox="0 0 130 215" overflow="visible">
        {/* Ground shadow */}
        <ellipse cx="65" cy="202" rx="30" ry="8" fill="rgba(0,0,0,0.55)" />

        <g transform={`translate(65, 0) scale(${facing}, 1) translate(-65, ${bob})`}>
          {/* Back Leg */}
          <g transform={`rotate(${-legSwing}, 65, 130)`}>
            <line x1="65" y1="130" x2="65" y2="190" stroke="#1E293B" strokeWidth="14" strokeLinecap="round" />
            <ellipse cx="70" cy="194" rx="11" ry="6" fill="#475569" />
          </g>

          {/* Back Arm */}
          <g transform={`rotate(${-armSwing}, 65, 78)`}>
            <line x1="65" y1="78" x2="65" y2="122" stroke="#64748B" strokeWidth="10" strokeLinecap="round" />
          </g>

          {/* Front Leg */}
          <g transform={`rotate(${legSwing}, 65, 130)`}>
            <line x1="65" y1="130" x2="65" y2="192" stroke="#334155" strokeWidth="14" strokeLinecap="round" />
            <ellipse cx="71" cy="196" rx="11" ry="6" fill="#CBD5E1" />
          </g>

          {/* Backpack */}
          <rect x="42" y="72" width="16" height="44" rx="6" fill="#0F172A" />

          {/* Jacket / Shirt Torso */}
          <path
            d="M52 68 Q65 62 78 68 L80 128 L50 128 Z"
            fill={maskedByGlare > 0.4 ? "#1E293B" : "#EA580C"}
          />
          {maskedByGlare < 0.4 && (
            <rect x="52" y="102" width="26" height="6" fill="#FDE047" opacity="0.85" />
          )}

          {/* Front Arm */}
          <g transform={`rotate(${armSwing}, 65, 78)`}>
            <line
              x1="65"
              y1="78"
              x2="65"
              y2="124"
              stroke={maskedByGlare > 0.4 ? "#334155" : "#FB923C"}
              strokeWidth="10"
              strokeLinecap="round"
            />
            <circle cx="65" cy="128" r="5" fill="#E0AC69" />
          </g>

          {/* Head */}
          <circle cx="66" cy="46" r="15" fill={maskedByGlare > 0.4 ? "#1E293B" : "#F1C27D"} />
          <path d="M51 44 Q55 28 74 32 Q80 35 76 41 Q62 39 54 48 Z" fill="#0F172A" />
        </g>

        {/* CV Detection Box */}
        {boxVariant !== "none" && (
          <g>
            <rect
              x="24"
              y="18"
              width="82"
              height="188"
              rx="6"
              fill="none"
              stroke={boxColor}
              strokeWidth="2.8"
              strokeDasharray={boxVariant !== "safe" ? "7 4" : undefined}
            />
            <rect x="-6" y="-12" width="142" height="26" rx="5" fill={boxColor} />
            <text
              x="65"
              y="6"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="12"
              fontWeight="800"
              fontFamily="Consolas, monospace"
            >
              {boxText || "PEDESTRIAN"}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
};

export interface Car3DProps {
  x: number;
  y: number;
  scale?: number;
  frame: number;
  headlightsOn?: boolean;
  glareFlare?: number;
  boxVariant?: "none" | "danger" | "safe";
  boxText?: string;
}

/** 3/4-perspective oncoming Sedan/SUV moving toward foreground right */
export const CarOncoming2D: React.FC<Car3DProps> = ({
  x,
  y,
  scale = 1,
  frame,
  headlightsOn = true,
  glareFlare = 0.6,
  boxVariant = "none",
  boxText,
}) => {
  const vibe = Math.sin(frame * 0.5) * 1.2;
  const boxColor = boxVariant === "danger" ? COLORS.red : COLORS.cyan;

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, -100%) scale(${scale})`,
        transformOrigin: "bottom center",
        pointerEvents: "none",
      }}
    >
      <svg width="310" height="205" viewBox="0 0 310 205" overflow="visible">
        {/* Ground Shadow */}
        <ellipse cx="155" cy="186" rx="135" ry="18" fill="rgba(0,0,0,0.68)" />

        <g transform={`translate(0, ${vibe})`}>
          {/* Tires */}
          <rect x="42" y="148" width="38" height="36" rx="8" fill="#090D16" />
          <rect x="224" y="148" width="40" height="36" rx="8" fill="#090D16" />

          {/* 3/4 SUV Chassis Body */}
          <path
            d="M32 108 L64 56 Q72 48 92 48 L208 48 Q228 48 238 62 L276 106 L286 154 Q286 164 272 166 L36 166 Q24 164 24 152 Z"
            fill="#1E293B"
            stroke="#475569"
            strokeWidth="2.5"
          />

          {/* Windshield & Side Glass */}
          <path d="M74 60 L204 60 L228 100 L54 100 Z" fill="#0F172A" stroke="#38BDF8" strokeOpacity="0.35" strokeWidth="1.5" />
          <path d="M84 65 L126 65 L104 95 L72 95 Z" fill="rgba(148, 163, 184, 0.16)" />

          {/* Front Grille & Bumper Detail */}
          <rect x="94" y="122" width="122" height="26" rx="6" fill="#090D16" stroke="#334155" strokeWidth="2" />
          <rect x="132" y="150" width="46" height="10" rx="2" fill="#E2E8F0" />

          {/* Headlights */}
          <path d="M36 116 L76 122 L72 138 L34 134 Z" fill={headlightsOn ? "#FEF9C3" : "#64748B"} />
          <path d="M274 116 L234 122 L238 138 L276 134 Z" fill={headlightsOn ? "#FEF9C3" : "#64748B"} />

          {/* Intense Headlight Starburst Glow */}
          {headlightsOn && glareFlare > 0.05 && (
            <g opacity={glareFlare}>
              <circle cx="54" cy="128" r={38 + glareFlare * 28} fill="rgba(254, 243, 199, 0.65)" />
              <circle cx="256" cy="128" r={38 + glareFlare * 28} fill="rgba(254, 243, 199, 0.65)" />
              <ellipse cx="54" cy="128" rx={75} ry={12} fill="rgba(255,255,255,0.65)" />
              <ellipse cx="256" cy="128" rx={75} ry={12} fill="rgba(255,255,255,0.65)" />
            </g>
          )}
        </g>

        {boxVariant !== "none" && (
          <g>
            <rect
              x="16"
              y="34"
              width="278"
              height="156"
              rx="6"
              fill="none"
              stroke={boxColor}
              strokeWidth="3"
            />
            <rect x="16" y="4" width="215" height="26" rx="5" fill={boxColor} />
            <text
              x="123"
              y="22"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="13"
              fontWeight="800"
              fontFamily="Consolas, monospace"
            >
              {boxText || "CAR • 18.4 km/h"}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
};
