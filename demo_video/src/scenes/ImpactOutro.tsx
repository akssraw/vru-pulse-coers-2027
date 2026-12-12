import React from "react";
import { Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { CarOncoming2D, Pedestrian2D, ScooterRider2D } from "../components/Characters2D";
import { KpiStatCard, TopBadgeBar } from "../components/HudOverlays";
import { Stage3D } from "../components/Stage3D";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

const ARCH_STEPS = [
  {
    step: "01",
    title: "Existing CCTV / Dashcam",
    sub: "₹0 New Roadside Hardware",
    accent: COLORS.amber,
  },
  {
    step: "02",
    title: "Indian Multi-Class CV",
    sub: "autorickshaw + 93.7% Helmet",
    accent: COLORS.cyan,
  },
  {
    step: "03",
    title: "Normalized SQLite + MoRTH",
    sub: "8 Tables • 1.36× Night Weight",
    accent: COLORS.emerald,
  },
  {
    step: "04",
    title: "Safe-Route Shield + Fixes",
    sub: "OSRM Bypass + ₹5k–₹65k Plan",
    accent: COLORS.white,
  },
];

const ROADMAP_PHASES = [
  {
    phase: "PHASE 1 • JAN 2027",
    title: "5–10 High-Risk Crossings",
    detail: "Corridor Safe-Route Shield & CCTV pilot (~₹2k–₹5k/mo software)",
    color: COLORS.emerald,
  },
  {
    phase: "PHASE 2 • Q2 2027",
    title: "Multi-Class Indian Weights",
    detail: "Drop-in IDD training + native autorickshaw class separation",
    color: COLORS.cyan,
  },
  {
    phase: "PHASE 3 • STATEWIDE",
    title: "iRAD / eDAR Schema Sync",
    detail: "PostgreSQL + PostGIS corridor feeds for CoERS & State Cells",
    color: COLORS.amber,
  },
];

export const ImpactOutro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Phase A (f 0..330): Junction transforms via luminous split-wipe (f 35..130)
  const wipePct = interpolate(frame, [35, 130], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const safetyProgress = interpolate(frame, [35, 130], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Safe characters cruise calmly across the upgraded corridor
  const scooterX = interpolate(frame, [0, 340], [340, 1360], { extrapolateRight: "clamp" });
  const scooterY = interpolate(frame, [0, 340], [835, 815], { extrapolateRight: "clamp" });
  const helmetDrop = spring({ frame: Math.max(0, frame - 95), fps, config: { damping: 12 } });

  // Pedestrian walks cleanly across bright tabletop zebra crossing
  const pedX = interpolate(frame, [20, 330], [1425, 930], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Car yields comfortably behind the raised crossing
  const carX = interpolate(frame, [0, 140], [870, 940], { extrapolateRight: "clamp" });
  const carY = interpolate(frame, [0, 140], [648, 635], { extrapolateRight: "clamp" });

  const pillSpring1 = spring({ frame: Math.max(0, frame - 90), fps, config: { damping: 14 } });
  const pillSpring2 = spring({ frame: Math.max(0, frame - 105), fps, config: { damping: 14 } });
  const pillSpring3 = spring({ frame: Math.max(0, frame - 120), fps, config: { damping: 14 } });

  // Phase B (f 330..570): Architecture + Honest Benchmark Proofs
  const archFade =
    frame < 325
      ? 0
      : frame < 550
      ? interpolate(frame, [325, 355], [0, 1], { extrapolateRight: "clamp" })
      : interpolate(frame, [550, 575], [1, 0], { extrapolateRight: "clamp" });

  // Phase C (f 570..750): Deployers & Scalability Roadmap
  const roadmapFade =
    frame < 565
      ? 0
      : frame < 735
      ? interpolate(frame, [565, 595], [0, 1], { extrapolateRight: "clamp" })
      : interpolate(frame, [735, 760], [1, 0], { extrapolateRight: "clamp" });

  // Phase D (f 735..900): Final Verification & Rule-01 Attribution Card
  const endFade = interpolate(frame, [735, 765], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div style={{ position: "relative", width: 1920, height: 1080, overflow: "hidden", background: COLORS.bgDeep }}>
      {/* Sidechain-Ducked 48kHz Uplifting Synth + SFX & Studio Mastered Voiceover Beats */}
      <Audio src={staticFile("audio/outro_bed_48k.wav")} volume={0.44} />
      <Sequence from={6} durationInFrames={154}>
        <Audio src={staticFile("audio/outro_b1.wav")} volume={1} />
      </Sequence>
      <Sequence from={162} durationInFrames={164}>
        <Audio src={staticFile("audio/outro_b2.wav")} volume={1} />
      </Sequence>
      <Sequence from={328} durationInFrames={232}>
        <Audio src={staticFile("audio/outro_b3.wav")} volume={1} />
      </Sequence>
      <Sequence from={562} durationInFrames={172}>
        <Audio src={staticFile("audio/outro_b4.wav")} volume={1} />
      </Sequence>
      <Sequence from={735} durationInFrames={165}>
        <Audio src={staticFile("audio/outro_b5.wav")} volume={1} />
      </Sequence>

      {/* Upgraded 3D Corridor Stage */}
      <Stage3D
        frame={frame}
        safetyProgress={safetyProgress}
        cameraZoom={1.01}
        glareIntensity={interpolate(safetyProgress, [0, 1], [0.45, 0.02])}
        calibrationGrid={safetyProgress * 0.4}
        roadScrollSpeed={0.6}
        rainIntensity={0.08}
      />

      <TopBadgeBar
        leftPill="VRU-PULSE  •  SAFE-ROUTE SHIELD & PILOT IMPACT"
        rightPill={
          safetyProgress > 0.6
            ? "SHIELD ACTIVE  •  BYPASS 96.0 / 100 + ₹35K SOLAR BEACONS"
            : "BEFORE -> AFTER UPGRADE WIPE"
        }
        accentColor={safetyProgress > 0.5 ? COLORS.emerald : COLORS.amber}
      />

      {/* Depth-Ordered Characters in Safe Upgraded Corridor */}
      <CarOncoming2D
        x={carX}
        y={carY}
        scale={0.66}
        frame={frame}
        headlightsOn
        glareFlare={0.14}
        boxVariant={safetyProgress > 0.6 && archFade < 0.3 ? "safe" : "none"}
        boxText="CAR • YIELDING"
      />

      <Pedestrian2D
        x={pedX}
        y={792}
        scale={1.02}
        frame={frame}
        walkSpeed={1.1}
        facing={-1}
        maskedByGlare={0}
        boxVariant={safetyProgress > 0.55 && archFade < 0.3 ? "safe" : "none"}
        boxText="PED • CLEAR VIEW"
      />

      <ScooterRider2D
        x={scooterX}
        y={scooterY}
        scale={1.08}
        frame={frame}
        spinSpeed={1.1}
        hasHelmet={safetyProgress > 0.35}
        helmetDrop={helmetDrop}
        boxVariant={safetyProgress > 0.6 && archFade < 0.3 ? "safe" : "none"}
        boxText="2W • HELMET 93.7%"
      />

      {/* Luminous Split-Wipe Beam (f 35..130) */}
      {wipePct > 0 && wipePct < 99 && (
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: `${wipePct}%`,
            width: 6,
            background: `linear-gradient(180deg, ${COLORS.cyan}, ${COLORS.emerald})`,
            boxShadow: `0 0 38px 14px ${COLORS.emerald}`,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Phase A Intervention Cost Callout Pills (f 110..335) */}
      {frame >= 105 && frame < 345 && (
        <div
          style={{
            position: "absolute",
            bottom: 52,
            left: 72,
            right: 72,
            display: "flex",
            justifyContent: "center",
            gap: 24,
            opacity: frame > 315 ? interpolate(frame, [315, 340], [1, 0]) : 1,
          }}
        >
          {[
            { label: "Safe-Route Shield Bypass", cost: "41.1 → 96.0 • 300m Cautions", prog: pillSpring1, col: COLORS.emerald },
            { label: "Solar LED + Raised Crossing", cost: "₹35,000–₹65,000 • PWD / NHAI", prog: pillSpring2, col: COLORS.amber },
            { label: "MoRTH 1.36× Night Calibration", cost: "₹15,000 Helmet Drive • Police", prog: pillSpring3, col: COLORS.cyan },
          ].map((item, idx) => (
            <div
              key={idx}
              style={{
                opacity: item.prog,
                transform: `translateY(${(1 - item.prog) * 24}px)`,
                background: "rgba(6, 11, 24, 0.88)",
                backdropFilter: "blur(12px)",
                border: `1.5px solid ${item.col}66`,
                borderRadius: 16,
                padding: "16px 26px",
              }}
            >
              <div style={{ color: item.col, fontFamily: FONT_MONO, fontSize: 15, fontWeight: 700 }}>
                {item.cost}
              </div>
              <div style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 21, fontWeight: 800, marginTop: 4 }}>
                {item.label}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Phase B: System Architecture & Honest Rule-02 Benchmarks (f 325..575) */}
      {archFade > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `rgba(6, 11, 24, ${0.84 * archFade})`,
            backdropFilter: `blur(${10 * archFade}px)`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            padding: "0 88px",
            opacity: archFade,
          }}
        >
          <div style={{ color: COLORS.cyanGlow, fontFamily: FONT_MONO, fontSize: 17, fontWeight: 700, letterSpacing: "0.1em" }}>
            END-TO-END PYTHON + SQL ARCHITECTURE  •  HONEST RULE-02 VALIDATION
          </div>
          <h2 style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 44, fontWeight: 900, margin: "10px 0 34px 0" }}>
            Measured Accuracy + Transparent Abstention
          </h2>

          {/* 4-Step Pipeline Flow */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 20, marginBottom: 38 }}>
            {ARCH_STEPS.map((node, idx) => {
              const s = spring({ frame: Math.max(0, frame - (335 + idx * 10)), fps, config: { damping: 14 } });
              return (
                <div
                  key={node.step}
                  style={{
                    opacity: s,
                    transform: `translateY(${(1 - s) * 20}px)`,
                    background: "rgba(15, 23, 42, 0.9)",
                    border: `1.5px solid ${node.accent}55`,
                    borderRadius: 18,
                    padding: "22px 24px",
                  }}
                >
                  <div style={{ color: node.accent, fontFamily: FONT_MONO, fontSize: 15, fontWeight: 800 }}>
                    STEP {node.step}
                  </div>
                  <div style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 22, fontWeight: 800, marginTop: 8 }}>
                    {node.title}
                  </div>
                  <div style={{ color: COLORS.slate300, fontFamily: FONT_MONO, fontSize: 14, marginTop: 8 }}>
                    {node.sub}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Real Measured Benchmarks */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 24 }}>
            <KpiStatCard
              value="92.1% / 93.7%"
              label="Fine-Tuned Helmet Model"
              sublabel="Day & Low-Light acc (171 CC-BY-4.0 crops, 5.6 ms)"
              accent={COLORS.emerald}
              progress={spring({ frame: Math.max(0, frame - 375), fps, config: { damping: 14 } })}
              ringPct={93.7}
            />
            <KpiStatCard
              value="Unknown (<0.65)"
              label="Rule-02 Honesty Gate"
              sublabel="Abstains cleanly under glare >240 or blur <45"
              accent={COLORS.amber}
              progress={spring({ frame: Math.max(0, frame - 390), fps, config: { damping: 14 } })}
            />
            <KpiStatCard
              value="41.1 → 96.0"
              label="Safe-Route Shield Lift"
              sublabel="Bhubaneswar Bypass • 109 CV Events Audited (0.41m)"
              accent={COLORS.cyan}
              progress={spring({ frame: Math.max(0, frame - 405), fps, config: { damping: 14 } })}
            />
          </div>
        </div>
      )}

      {/* Phase C: Deployers & Scalability Roadmap (f 565..760) */}
      {roadmapFade > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `rgba(6, 11, 24, ${0.86 * roadmapFade})`,
            backdropFilter: `blur(${10 * roadmapFade}px)`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            padding: "0 96px",
            opacity: roadmapFade,
          }}
        >
          <div style={{ color: COLORS.emeraldGlow, fontFamily: FONT_MONO, fontSize: 17, fontWeight: 700, letterSpacing: "0.1em" }}>
            RULE 04 DEPLOYMENT & SCALE  •  BUILT FOR MUNICIPAL ACTION
          </div>
          <h2 style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 46, fontWeight: 900, margin: "10px 0 24px 0" }}>
            Who Deploys VRU-Pulse & How It Scales
          </h2>

          {/* Deployer Chips */}
          <div style={{ display: "flex", gap: 16, marginBottom: 42, flexWrap: "wrap" }}>
            {[
              "Two-Wheeler Riders & Commuters",
              "Smart City Command Centers (ICCC)",
              "Municipal Engineering & PWD / NHAI",
              "State Traffic Police",
              "University & Campus Safety Cells",
            ].map((dep) => (
              <span
                key={dep}
                style={{
                  background: "rgba(16, 185, 129, 0.14)",
                  border: `1px solid ${COLORS.emerald}66`,
                  color: COLORS.emeraldGlow,
                  fontFamily: FONT_SANS,
                  fontSize: 18,
                  fontWeight: 700,
                  padding: "10px 20px",
                  borderRadius: 999,
                }}
              >
                {dep}
              </span>
            ))}
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 28 }}>
            {ROADMAP_PHASES.map((rm, idx) => {
              const s = spring({ frame: Math.max(0, frame - (580 + idx * 14)), fps, config: { damping: 14 } });
              return (
                <div
                  key={rm.phase}
                  style={{
                    opacity: s,
                    transform: `translateY(${(1 - s) * 26}px)`,
                    background: "rgba(15, 23, 42, 0.92)",
                    borderTop: `4px solid ${rm.color}`,
                    borderRadius: 18,
                    padding: "28px 30px",
                    boxShadow: "0 18px 44px rgba(0,0,0,0.45)",
                  }}
                >
                  <div style={{ color: rm.color, fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800 }}>
                    {rm.phase}
                  </div>
                  <div style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 28, fontWeight: 800, marginTop: 10 }}>
                    {rm.title}
                  </div>
                  <div style={{ color: COLORS.slate300, fontFamily: FONT_SANS, fontSize: 19, marginTop: 12, lineHeight: 1.45 }}>
                    {rm.detail}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Phase D: Verified Repo + Open-Source Credits End Card (f 750..900) */}
      {endFade > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `radial-gradient(circle at 50% 42%, rgba(16, 40, 68, ${0.96 * endFade}), rgba(5, 9, 20, ${0.99 * endFade}))`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            padding: "0 90px",
            opacity: endFade,
          }}
        >
          <div
            style={{
              color: COLORS.amberGlow,
              fontFamily: FONT_MONO,
              fontSize: 19,
              fontWeight: 700,
              letterSpacing: "0.1em",
              marginBottom: 14,
            }}
          >
            CoERS IIT MADRAS ROAD SAFETY HACKATHON 2027  •  THEME 02
          </div>

          <div
            style={{
              fontFamily: FONT_SANS,
              fontSize: 96,
              fontWeight: 900,
              color: COLORS.white,
              letterSpacing: "-0.03em",
              lineHeight: 1,
            }}
          >
            VRU-Pulse
          </div>

          <div
            style={{
              color: COLORS.cyanGlow,
              fontFamily: FONT_MONO,
              fontSize: 17,
              fontWeight: 800,
              letterSpacing: "0.14em",
              marginTop: 12,
            }}
          >
            V.R.U. = VULNERABLE ROAD USERS  •  TWO-WHEELERS &amp; PEDESTRIANS
          </div>

          <div style={{ color: COLORS.slate300, fontFamily: FONT_SANS, fontSize: 25, fontWeight: 600, marginTop: 18 }}>
            Safe-Route Shield + Zero Roadside Hardware  •  Protecting Riders & Pedestrians Before Crashes Happen
          </div>

          <div style={{ display: "flex", gap: 20, marginTop: 38, flexWrap: "wrap", justifyContent: "center" }}>
            <div
              style={{
                padding: "14px 28px",
                borderRadius: 12,
                background: "rgba(16, 185, 129, 0.16)",
                border: `1.5px solid ${COLORS.emerald}`,
                color: COLORS.emeraldGlow,
                fontFamily: FONT_MONO,
                fontSize: 19,
                fontWeight: 800,
              }}
            >
              20 / 20 PYTEST VERIFIED
            </div>
            <div
              style={{
                padding: "14px 28px",
                borderRadius: 12,
                background: "rgba(56, 189, 248, 0.16)",
                border: `1.5px solid ${COLORS.cyan}`,
                color: COLORS.cyanGlow,
                fontFamily: FONT_MONO,
                fontSize: 19,
                fontWeight: 800,
              }}
            >
              github.com/akssraw/vru-pulse-coers-2027
            </div>
          </div>

          {/* Rule-01 Attribution Footer */}
          <div
            style={{
              marginTop: 54,
              padding: "18px 30px",
              borderRadius: 14,
              background: "rgba(15, 23, 42, 0.85)",
              border: `1px solid ${COLORS.cardBorder}`,
              color: COLORS.slate400,
              fontFamily: FONT_MONO,
              fontSize: 14,
              textAlign: "center",
              maxWidth: 1380,
              lineHeight: 1.6,
            }}
          >
            <strong style={{ color: COLORS.slate100 }}>Rule 01 Credits:</strong> Ultralytics YOLOv8n & YOLOv8n-cls • OpenCV •
            Streamlit • Folium • Plotly • SQLite • Pytest • shravya11/bike-helmet-dataset (CC-BY-4.0) • OpenStreetMap & OSRM (ODbL) •
            Wikimedia Commons Mumbai Clip (CC0) • Intel IoT DevKit (Apache-2.0) • MoRTH & TN Crash CSVs • Roam Frame Clip
          </div>
        </div>
      )}
    </div>
  );
};
