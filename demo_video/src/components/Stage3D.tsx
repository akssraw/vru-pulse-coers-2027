import React from "react";
import { interpolate } from "remotion";
import { COLORS } from "../theme";

export interface Stage3DProps {
  /** Frame counter driving parallax scroll, flicker, and beacons */
  frame: number;
  /** 0 = hazardous unlit dusk crossing, 1 = upgraded illuminated corridor */
  safetyProgress: number;
  /** Optional subtle camera zoom/pan progression */
  cameraZoom?: number;
  /** 0..1 intensity of oncoming headlight bloom across crossing */
  glareIntensity?: number;
  /** 0..1 visibility of cyan homography calibration ground grid */
  calibrationGrid?: number;
  /** Speed factor for scrolling lane lines (0 stops traffic for bullet-time freeze) */
  roadScrollSpeed?: number;
  /** Subtle ambient rain/dust particle amount */
  rainIntensity?: number;
}

const CITY_BUILDINGS = [
  { x: 40, w: 130, h: 250, depth: 18, winRows: 7 },
  { x: 185, w: 95, h: 185, depth: 14, winRows: 5 },
  { x: 295, w: 155, h: 310, depth: 22, winRows: 9 },
  { x: 470, w: 110, h: 215, depth: 16, winRows: 6 },
  { x: 610, w: 145, h: 270, depth: 20, winRows: 8 },
  { x: 1120, w: 140, h: 280, depth: 20, winRows: 8 },
  { x: 1280, w: 105, h: 200, depth: 15, winRows: 6 },
  { x: 1405, w: 165, h: 325, depth: 24, winRows: 10 },
  { x: 1590, w: 120, h: 230, depth: 18, winRows: 7 },
  { x: 1730, w: 150, h: 260, depth: 20, winRows: 8 },
];

export const Stage3D: React.FC<Stage3DProps> = ({
  frame,
  safetyProgress,
  cameraZoom = 1,
  glareIntensity = 0,
  calibrationGrid = 0,
  roadScrollSpeed = 1,
  rainIntensity = 0.25,
}) => {
  const sp = Math.max(0, Math.min(1, safetyProgress));
  const roadPhase = (frame * 5.2 * roadScrollSpeed) % 160;
  const parallaxShift = Math.sin(frame * 0.015) * 14;

  // Flickering broken sodium light when unsafe, bright steady LED when safe
  const flicker =
    sp < 0.35
      ? 0.2 + 0.12 * Math.sin(frame * 0.9) * Math.cos(frame * 1.7)
      : interpolate(sp, [0.35, 0.8], [0.3, 1], { extrapolateRight: "clamp" });

  // Solar amber beacon pulse in upgraded corridor
  const beaconPulse = 0.45 + 0.55 * Math.abs(Math.sin(frame * 0.22));

  const horizonY = 470;

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        overflow: "hidden",
        background: `linear-gradient(180deg, ${
          sp > 0.5 ? COLORS.bgSafeSkyTop : COLORS.bgSkyTop
        } 0%, ${sp > 0.5 ? COLORS.bgSafeHorizon : COLORS.bgSkyHorizon} 42%, ${
          sp > 0.5 ? "#1A3D5A" : COLORS.bgWarmHorizon
        } 52%, ${COLORS.asphaltDark} 100%)`,
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `scale(${cameraZoom}) translate3d(${parallaxShift * 0.3}px, 0, 0)`,
          transformOrigin: "50% 62%",
        }}
      >
        {/* Distant atmospheric glow at horizon */}
        <div
          style={{
            position: "absolute",
            left: "10%",
            right: "10%",
            top: horizonY - 170,
            height: 260,
            background:
              sp > 0.5
                ? "radial-gradient(ellipse at 50% 70%, rgba(56, 189, 248, 0.22), rgba(16, 185, 129, 0.08) 50%, transparent 75%)"
                : "radial-gradient(ellipse at 50% 70%, rgba(245, 158, 11, 0.22), rgba(239, 68, 68, 0.08) 50%, transparent 75%)",
            pointerEvents: "none",
          }}
        />

        {/* Parallax 3D-extruded Indian City Skyline + Metro Viaduct */}
        <svg
          width="1920"
          height="540"
          viewBox="0 0 1920 540"
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            transform: `translate3d(${parallaxShift * 0.55}px, 0, 0)`,
          }}
        >
          <defs>
            <linearGradient id="bldgFrontDark" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={sp > 0.5 ? "#162A47" : "#161B33"} />
              <stop offset="100%" stopColor="#090D19" />
            </linearGradient>
            <linearGradient id="bldgSideDark" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor={sp > 0.5 ? "#214068" : "#242848"} />
              <stop offset="100%" stopColor="#0E1426" />
            </linearGradient>
          </defs>

          {/* Subtle crescent moon / night haze disc */}
          <circle
            cx="1540"
            cy="115"
            r="34"
            fill={sp > 0.5 ? "#BAE6FD" : "#FDE68A"}
            opacity="0.22"
          />

          {/* Distant Metro flyover silhouette */}
          <g opacity="0.58">
            <rect x="-40" y="340" width="2000" height="18" fill="#131B31" />
            <rect x="-40" y="335" width="2000" height="5" fill={sp > 0.5 ? "#38BDF8" : "#F59E0B"} opacity="0.28" />
            {[120, 440, 760, 1080, 1400, 1720].map((px) => (
              <path
                key={px}
                d={`M${px - 18} 480 L${px - 10} 358 L${px + 10} 358 L${px + 18} 480 Z`}
                fill="#0D1324"
              />
            ))}
          </g>

          {/* 3D Isometric Extruded City Buildings */}
          {CITY_BUILDINGS.map((b, i) => {
            const topY = horizonY - b.h;
            const winColor = sp > 0.5 ? "#7DD3FC" : i % 2 === 0 ? "#FCD34D" : "#FDBA74";
            return (
              <g key={i}>
                {/* 3D right extrusion face */}
                <polygon
                  points={`${b.x + b.w},${topY} ${b.x + b.w + b.depth},${topY + 12} ${
                    b.x + b.w + b.depth
                  },${horizonY} ${b.x + b.w},${horizonY}`}
                  fill="url(#bldgSideDark)"
                />
                {/* Main building facade */}
                <rect
                  x={b.x}
                  y={topY}
                  width={b.w}
                  height={b.h}
                  fill="url(#bldgFrontDark)"
                  stroke="rgba(148,163,184,0.08)"
                  strokeWidth="1"
                />
                {/* Top rim edge */}
                <line
                  x1={b.x}
                  y1={topY}
                  x2={b.x + b.w}
                  y2={topY}
                  stroke={sp > 0.5 ? "rgba(56,189,248,0.28)" : "rgba(245,158,11,0.22)"}
                  strokeWidth="2"
                />
                {/* Lit apartment windows */}
                {Array.from({ length: b.winRows }).map((_, r) =>
                  [0, 1, 2].map((c) => {
                    const lit = ((i * 7 + r * 3 + c * 5) % 4) !== 0;
                    if (!lit) return null;
                    return (
                      <rect
                        key={`${r}-${c}`}
                        x={b.x + 14 + c * ((b.w - 34) / 3)}
                        y={topY + 20 + r * 24}
                        width={16}
                        height={10}
                        rx={1.5}
                        fill={winColor}
                        opacity={0.18 + ((r + c) % 3) * 0.14}
                      />
                    );
                  })
                )}
              </g>
            );
          })}

          {/* Distant Horizon Campus / Highway Signboard */}
          <g transform="translate(755, 295)">
            <rect x="22" y="65" width="8" height="115" fill="#1E293B" />
            <rect x="380" y="65" width="8" height="115" fill="#1E293B" />
            <rect
              x="0"
              y="10"
              width="410"
              height="60"
              rx="8"
              fill={sp > 0.5 ? "#064E3B" : "#1E293B"}
              stroke={sp > 0.5 ? "#34D399" : "#475569"}
              strokeWidth="2.5"
            />
            <text
              x="205"
              y="37"
              textAnchor="middle"
              fill="#F8FAFC"
              fontSize="16"
              fontWeight="700"
              fontFamily="Segoe UI, sans-serif"
            >
              {sp > 0.5 ? "SAFE CORRIDOR • SCHOOL / CAMPUS ZONE" : "UNLIT ARTERIAL CROSSING • 6:30–11:00 PM"}
            </text>
            <text
              x="205"
              y="56"
              textAnchor="middle"
              fill={sp > 0.5 ? "#A7F3D0" : "#FBBF24"}
              fontSize="12"
              fontWeight="600"
              fontFamily="Consolas, monospace"
            >
              {sp > 0.5 ? "SOLAR BEACONS ACTIVE • SPEED TABLE AHEAD" : "NO ZEBRA MARKING • STREETLIGHTS FAULT"}
            </text>
          </g>
        </svg>

        {/* True 3D Perspective Road Plane + Sidewalks + Crosswalk + Calibration Mesh */}
        <svg
          width="1920"
          height="650"
          viewBox="0 0 1920 650"
          style={{
            position: "absolute",
            top: 430,
            left: 0,
            transform: `translate3d(${parallaxShift}px, 0, 0)`,
          }}
        >
          <defs>
            <linearGradient id="asphaltGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#121826" />
              <stop offset="30%" stopColor={sp > 0.5 ? "#19253C" : "#181E2E"} />
              <stop offset="100%" stopColor="#0C101B" />
            </linearGradient>
            <linearGradient id="sidewalkGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1F273B" />
              <stop offset="100%" stopColor="#111624" />
            </linearGradient>
            <linearGradient id="glareConeGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="rgba(255, 250, 225, 0.92)" />
              <stop offset="35%" stopColor="rgba(253, 224, 130, 0.55)" />
              <stop offset="100%" stopColor="rgba(253, 224, 130, 0)" />
            </linearGradient>
            <radialGradient id="lampPoolAmber" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor={`rgba(245, 158, 11, ${0.42 * flicker})`} />
              <stop offset="60%" stopColor={`rgba(245, 158, 11, ${0.14 * flicker})`} />
              <stop offset="100%" stopColor="rgba(245, 158, 11, 0)" />
            </radialGradient>
            <radialGradient id="lampPoolLED" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="rgba(186, 230, 253, 0.52)" />
              <stop offset="50%" stopColor="rgba(56, 189, 248, 0.20)" />
              <stop offset="100%" stopColor="rgba(56, 189, 248, 0)" />
            </radialGradient>
          </defs>

          {/* Far background ground strip at horizon y=40 */}
          <rect x="-100" y="0" width="2120" height="75" fill="#0B101D" />

          {/* Left Footpath / Sidewalk in 3D perspective */}
          <polygon points="-120,65 560,65 240,650 -160,650" fill="url(#sidewalkGrad)" />
          {/* Right Footpath / Sidewalk in 3D perspective */}
          <polygon points="1360,65 2040,65 2080,650 1680,650" fill="url(#sidewalkGrad)" />

          {/* Main 3D Asphalt Carriageway Trapezoid (Vanishing Point toward center) */}
          <polygon
            points="560,65 1360,65 1680,650 240,650"
            fill="url(#asphaltGrad)"
          />

          {/* 3D Sidewalk Curbs (Extruded vertical height edge for true 3D depth feel) */}
          <polygon points="560,65 572,65 256,650 240,650" fill="#334155" />
          <polygon points="1348,65 1360,65 1680,650 1664,650" fill="#334155" />

          {/* Road Edge Reflective Lines */}
          <line x1="590" y1="65" x2="292" y2="650" stroke={sp > 0.5 ? "#E2E8F0" : "#64748B"} strokeWidth="4" opacity="0.65" />
          <line x1="1330" y1="65" x2="1628" y2="650" stroke={sp > 0.5 ? "#E2E8F0" : "#64748B"} strokeWidth="4" opacity="0.65" />

          {/* Animated Scrolling Dashed Center & Lane Lines in True Foreshortening */}
          {Array.from({ length: 7 }).map((_, idx) => {
            const tRaw = ((idx * 160 + roadPhase) % 1120) / 1120;
            // Non-linear perspective spacing (closer together near horizon, larger near camera)
            const t1 = Math.pow(tRaw, 2.05);
            const t2 = Math.pow(Math.min(1, tRaw + 0.055), 2.05);
            const y1 = 68 + t1 * 582;
            const y2 = 68 + t2 * 582;
            const w1 = 2 + t1 * 10;
            const w2 = 3 + t2 * 12;
            return (
              <g key={idx} opacity={0.28 + t1 * 0.65}>
                {/* Center amber double-dash divider */}
                <polygon
                  points={`${960 - w1 * 0.6},${y1} ${960 + w1 * 0.6},${y1} ${960 + w2 * 0.6},${y2} ${960 - w2 * 0.6},${y2}`}
                  fill={sp > 0.5 ? "#FBBF24" : "#94A3B8"}
                />
                {/* Left sub-lane marker */}
                <line
                  x1={interpolate(t1, [0, 1], [775, 625])}
                  y1={y1}
                  x2={interpolate(t2, [0, 1], [775, 625])}
                  y2={y2}
                  stroke="#94A3B8"
                  strokeWidth={1.5 + t1 * 3}
                  opacity="0.45"
                />
                {/* Right sub-lane marker */}
                <line
                  x1={interpolate(t1, [0, 1], [1145, 1295])}
                  y1={y1}
                  x2={interpolate(t2, [0, 1], [1145, 1295])}
                  y2={y2}
                  stroke="#94A3B8"
                  strokeWidth={1.5 + t1 * 3}
                  opacity="0.45"
                />
              </g>
            );
          })}

          {/* Crosswalk / Raised Tabletop Crossing at Foreground-Mid Plane (y=295..410) */}
          <g>
            {/* Unsafe state: barely visible cracked old paint marks */}
            {sp < 0.9 && (
              <g opacity={(1 - sp) * 0.25}>
                {[0, 1, 2, 3, 4, 5].map((k) => {
                  const xTop = 490 + k * 155;
                  const xBot = 415 + k * 180;
                  return (
                    <polygon
                      key={k}
                      points={`${xTop},305 ${xTop + 62},305 ${xBot + 82},388 ${xBot},388`}
                      fill="#94A3B8"
                    />
                  );
                })}
              </g>
            )}

            {/* Safe upgraded state: Raised 3D Tabletop Crossing + Rumble Strips + Glowing Solar Studs */}
            {sp > 0.05 && (
              <g opacity={sp}>
                {/* 3D Speed-table asphalt platform */}
                <polygon
                  points="435,288 1485,288 1538,412 382,412"
                  fill="#24314A"
                  stroke="#38BDF8"
                  strokeOpacity="0.35"
                  strokeWidth="2"
                />
                {/* Raised front ramp bevel */}
                <polygon points="382,412 1538,412 1546,426 374,426" fill="#0F172A" />
                {/* Bright painted Zebra bars + Amber Chevrons */}
                {[0, 1, 2, 3, 4, 5, 6].map((k) => {
                  const xTop = 475 + k * 145;
                  const xBot = 430 + k * 158;
                  return (
                    <polygon
                      key={k}
                      points={`${xTop},302 ${xTop + 72},302 ${xBot + 86},396 ${xBot},396`}
                      fill="#F8FAFC"
                      opacity="0.92"
                    />
                  );
                })}
                {/* Solar Cat-Eye Road Studs along crosswalk leading edge */}
                {[0, 1, 2, 3, 4, 5, 6, 7].map((s) => (
                  <circle
                    key={s}
                    cx={420 + s * 154}
                    cy={291}
                    r={4.5}
                    fill="#FBBF24"
                    opacity={0.55 + 0.45 * beaconPulse}
                  />
                ))}
              </g>
            )}
          </g>

          {/* Cyan Homography Calibration Grid Overlay (4-Pt Road Perspective) */}
          {calibrationGrid > 0.01 && (
            <g opacity={calibrationGrid}>
              <polygon
                points="520,220 1400,220 1560,500 360,500"
                fill="rgba(56, 189, 248, 0.08)"
                stroke="#38BDF8"
                strokeWidth="2.5"
                strokeDasharray="10 8"
              />
              {/* Sub-grid meter lines */}
              {[0.25, 0.5, 0.75].map((t) => {
                const y = interpolate(t, [0, 1], [220, 500]);
                const xl = interpolate(t, [0, 1], [520, 360]);
                const xr = interpolate(t, [0, 1], [1400, 1560]);
                return (
                  <line
                    key={t}
                    x1={xl}
                    y1={y}
                    x2={xr}
                    y2={y}
                    stroke="#38BDF8"
                    strokeWidth="1.5"
                    opacity="0.55"
                  />
                );
              })}
              {/* 4 Calibration Anchor Nodes */}
              {[
                [520, 220],
                [1400, 220],
                [1560, 500],
                [360, 500],
              ].map(([cx, cy], idx) => (
                <g key={idx}>
                  <circle cx={cx} cy={cy} r="9" fill="#0F172A" stroke="#38BDF8" strokeWidth="3" />
                  <circle cx={cx} cy={cy} r="3.5" fill="#38BDF8" />
                </g>
              ))}
              <text
                x="960"
                y="474"
                textAnchor="middle"
                fill="#7DD3FC"
                fontSize="15.5"
                fontFamily="Consolas, monospace"
                fontWeight="700"
              >
                CALIBRATED ROAD PLANE • 3.5m STANDARD LANE HOMOGRAPHY
              </text>
            </g>
          )}

          {/* Ground Light Pools from Overhead Streetlights */}
          <ellipse
            cx="520"
            cy="355"
            rx="340"
            ry="110"
            fill={sp > 0.5 ? "url(#lampPoolLED)" : "url(#lampPoolAmber)"}
          />
          <ellipse
            cx="1410"
            cy="355"
            rx="340"
            ry="110"
            fill={sp > 0.5 ? "url(#lampPoolLED)" : "url(#lampPoolAmber)"}
          />

          {/* Volumetric Headlight Glare Bloom Cones across Road when Glare Active */}
          {glareIntensity > 0.02 && (
            <g opacity={glareIntensity}>
              <polygon
                points="680,295 1420,165 1540,460 660,360"
                fill="url(#glareConeGrad)"
              />
              <ellipse cx="675" cy="325" rx="95" ry="60" fill="rgba(255, 250, 220, 0.72)" />
            </g>
          )}
        </svg>

        {/* Left & Right Overhead 3D Streetlamps + Upgraded Solar Chevron Beacons */}
        <svg
          width="1920"
          height="1080"
          viewBox="0 0 1920 1080"
          style={{
            position: "absolute",
            inset: 0,
            transform: `translate3d(${parallaxShift * 1.1}px, 0, 0)`,
            pointerEvents: "none",
          }}
        >
          {/* Left Streetlamp Pole + Cantilever */}
          <g>
            <path d="M290 790 L302 220 L485 205 L485 220 L318 235 L310 790 Z" fill="#1E293B" />
            <ellipse
              cx="470"
              cy="223"
              rx="28"
              ry="9"
              fill={sp > 0.5 ? "#E0F2FE" : "#F59E0B"}
              opacity={sp > 0.5 ? 0.95 : flicker}
            />
            {/* Solar Chevron Flashing Beacon Box attached cleanly on pole */}
            {sp > 0.1 && (
              <g opacity={sp} transform="translate(274, 415)">
                <rect x="0" y="0" width="48" height="105" rx="8" fill="#0F172A" stroke="#F59E0B" strokeWidth="2.5" />
                <circle cx="24" cy="28" r="14" fill="#FBBF24" opacity={beaconPulse} />
                <circle cx="24" cy="74" r="14" fill="#FBBF24" opacity={1.1 - beaconPulse} />
              </g>
            )}
          </g>

          {/* Right Streetlamp Pole + Cantilever */}
          <g>
            <path d="M1630 790 L1618 220 L1435 205 L1435 220 L1602 235 L1610 790 Z" fill="#1E293B" />
            <ellipse
              cx="1450"
              cy="223"
              rx="28"
              ry="9"
              fill={sp > 0.5 ? "#E0F2FE" : "#F59E0B"}
              opacity={sp > 0.5 ? 0.95 : flicker * 0.65}
            />
            {sp > 0.1 && (
              <g opacity={sp} transform="translate(1598, 415)">
                <rect x="0" y="0" width="48" height="105" rx="8" fill="#0F172A" stroke="#F59E0B" strokeWidth="2.5" />
                <circle cx="24" cy="28" r="14" fill="#FBBF24" opacity={beaconPulse} />
                <circle cx="24" cy="74" r="14" fill="#FBBF24" opacity={1.1 - beaconPulse} />
              </g>
            )}
          </g>

          {/* Subtle Rain / Atmospheric Dusk Streaks */}
          {rainIntensity > 0 &&
            Array.from({ length: 24 }).map((_, r) => {
              const rx = ((r * 173 + frame * 18) % 2100) - 90;
              const ry = ((r * 97 + frame * 29) % 1200) - 100;
              return (
                <line
                  key={r}
                  x1={rx}
                  y1={ry}
                  x2={rx - 12}
                  y2={ry + 36}
                  stroke="#94A3B8"
                  strokeWidth="1.4"
                  opacity={rainIntensity * 0.25}
                />
              );
            })}
        </svg>
      </div>
    </div>
  );
};
