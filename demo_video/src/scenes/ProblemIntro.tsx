import React from "react";
import { Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { CarOncoming2D, Pedestrian2D, ScooterRider2D } from "../components/Characters2D";
import { KpiStatCard, TopBadgeBar } from "../components/HudOverlays";
import { Stage3D } from "../components/Stage3D";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const ProblemIntro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Camera zoom gently tightens into the conflict moment, then pulls out smoothly
  const cameraZoom =
    frame < 240
      ? interpolate(frame, [0, 240], [1.04, 1.0], { extrapolateRight: "clamp" })
      : frame < 360
      ? interpolate(frame, [240, 310], [1.0, 1.07], { extrapolateRight: "clamp" })
      : interpolate(frame, [360, 440], [1.07, 1.01], { extrapolateRight: "clamp" });

  // Bullet-time slowdown at peak near-miss (f=240..360)
  const freezeFactor =
    frame < 225
      ? 1
      : frame < 360
      ? interpolate(frame, [225, 252], [1, 0], { extrapolateRight: "clamp" })
      : 0.2;

  // Motion trajectories clamped smoothly at conflict peak (frame 252)
  const motionFrame = Math.min(frame, 252);

  // 2D Scooter Rider moves forward from left lane into mid-frame
  const scooterX = interpolate(motionFrame, [0, 252], [290, 745], { extrapolateRight: "clamp" });
  const scooterY = interpolate(motionFrame, [0, 252], [755, 835], { extrapolateRight: "clamp" });
  const scooterScale = interpolate(motionFrame, [0, 252], [0.85, 1.12], { extrapolateRight: "clamp" });

  // 2D Pedestrian steps off right footpath toward the dark crossing
  const pedX = interpolate(motionFrame, [0, 252], [1495, 1145], { extrapolateRight: "clamp" });
  const pedY = interpolate(motionFrame, [0, 252], [795, 815], { extrapolateRight: "clamp" });
  const pedScale = interpolate(motionFrame, [0, 252], [0.95, 1.04], { extrapolateRight: "clamp" });

  // Oncoming SUV/Car zooms closer down center-right lane
  const carX = interpolate(motionFrame, [0, 252], [1030, 965], { extrapolateRight: "clamp" });
  const carY = interpolate(motionFrame, [0, 252], [585, 800], { extrapolateRight: "clamp" });
  const carScale = interpolate(motionFrame, [0, 252], [0.32, 1.05], { extrapolateRight: "clamp" });

  // Intense headlight bloom ramps up as car approaches crossing
  const glareIntensity = interpolate(motionFrame, [105, 235], [0.05, 0.88], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Detection scan reveals CV boxes + cyan homography mesh after frame 242
  const detectAlpha = interpolate(frame, [242, 268], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const scanLineX = interpolate(frame, [238, 295], [-120, 2040], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Evidence overlay (0:12 - 0:15.8 -> f 360..476)
  const evidenceFade =
    frame < 360
      ? 0
      : frame < 470
      ? interpolate(frame, [360, 390], [0, 1], { extrapolateRight: "clamp" })
      : interpolate(frame, [470, 494], [1, 0], { extrapolateRight: "clamp" });

  // Hero Reveal Lockup (0:16.0 - 0:20 -> f 480..600)
  const heroFade = interpolate(frame, [480, 510], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const heroSpring = spring({ frame: Math.max(0, frame - 482), fps, config: { damping: 14 } });

  // Card stagger springs for CoERS Evidence
  const sCard1 = spring({ frame: Math.max(0, frame - 368), fps, config: { damping: 14 } });
  const sCard2 = spring({ frame: Math.max(0, frame - 384), fps, config: { damping: 14 } });
  const sCard3 = spring({ frame: Math.max(0, frame - 400), fps, config: { damping: 14 } });

  const captionOpacity =
    frame < 15
      ? interpolate(frame, [0, 15], [0, 1])
      : frame > 335
      ? interpolate(frame, [335, 355], [1, 0], { extrapolateRight: "clamp" })
      : 1;

  return (
    <div style={{ position: "relative", width: 1920, height: 1080, overflow: "hidden", background: COLORS.bgDeep }}>
      {/* Sidechain-Ducked 48kHz Ambient Synth + SFX & Studio Mastered Voiceover Beats */}
      <Audio src={staticFile("audio/intro_bed_48k.wav")} volume={0.44} />
      <Sequence from={4} durationInFrames={158}>
        <Audio src={staticFile("audio/intro_b1.wav")} volume={1} />
      </Sequence>
      <Sequence from={164} durationInFrames={184}>
        <Audio src={staticFile("audio/intro_b2.wav")} volume={1} />
      </Sequence>
      <Sequence from={350} durationInFrames={134}>
        <Audio src={staticFile("audio/intro_b3.wav")} volume={1} />
      </Sequence>
      <Sequence from={480} durationInFrames={120}>
        <Audio src={staticFile("audio/intro_b4.wav")} volume={1} />
      </Sequence>

      {/* 3D Perspective Unlit Dusk Crossing */}
      <Stage3D
        frame={motionFrame}
        safetyProgress={0}
        cameraZoom={cameraZoom}
        glareIntensity={glareIntensity}
        calibrationGrid={detectAlpha * 0.72}
        roadScrollSpeed={freezeFactor}
        rainIntensity={0.35}
      />

      {/* Top Metadata Pills */}
      <TopBadgeBar
        leftPill="CoERS IIT MADRAS 2027  •  THEME 02"
        rightPill={
          frame < 240
            ? "6:30 PM – 11:00 PM  •  UNLIT URBAN CROSSING"
            : "CV SCAN: LUM 64.3  |  GLARE PEAK > 240  |  BLUR < 45"
        }
        accentColor={frame < 240 ? COLORS.amber : COLORS.red}
        opacity={1 - heroFade * 0.4}
      />

      {/* Depth-Ordered 2D Characters in 3D Space */}
      <CarOncoming2D
        x={carX}
        y={carY}
        scale={carScale}
        frame={motionFrame}
        headlightsOn
        glareFlare={glareIntensity}
        boxVariant={detectAlpha > 0.4 ? "danger" : "none"}
        boxText="CAR • 18.4 km/h"
      />

      <Pedestrian2D
        x={pedX}
        y={pedY}
        scale={pedScale}
        frame={motionFrame}
        walkSpeed={frame < 238 ? 1 : 0}
        facing={-1}
        maskedByGlare={glareIntensity * 0.85}
        boxVariant={detectAlpha > 0.4 ? "unknown" : "none"}
        boxText="PED • GLARE MASKED"
      />

      <ScooterRider2D
        x={scooterX}
        y={scooterY}
        scale={scooterScale}
        frame={motionFrame}
        spinSpeed={freezeFactor}
        hasHelmet={false}
        boxVariant={detectAlpha > 0.4 ? "danger" : "none"}
        boxText="2W • NO HELMET"
      />

      {/* Calibrated Meter & Close-Pass Vectors between Car, Scooter & Pedestrian */}
      {detectAlpha > 0.02 && evidenceFade < 0.85 && (
        <svg
          width="1920"
          height="1080"
          viewBox="0 0 1920 1080"
          style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity: detectAlpha * (1 - evidenceFade) }}
        >
          {/* Close-Pass Line: Scooter <-> Car */}
          <line x1={825} y1={795} x2={935} y2={775} stroke={COLORS.red} strokeWidth="4" strokeDasharray="8 6" />
          <line x1={560} y1={566} x2={825} y2={795} stroke={COLORS.redGlow} strokeWidth="2" opacity="0.6" />
          <circle cx={825} cy={795} r="7" fill={COLORS.red} />
          <circle cx={935} cy={775} r="7" fill={COLORS.red} />
          <rect x="405" y="520" width="242" height="44" rx="10" fill="rgba(127, 29, 29, 0.94)" stroke={COLORS.redGlow} strokeWidth="2" />
          <text x="526" y="548" textAnchor="middle" fill="#FFFFFF" fontSize="18" fontWeight="800" fontFamily={FONT_MONO}>
            CLOSE-PASS: 0.41 m
          </text>

          {/* Crossing Conflict Line: Car <-> Pedestrian */}
          <line x1={1035} y1={775} x2={1135} y2={790} stroke={COLORS.amber} strokeWidth="4" strokeDasharray="8 6" />
          <line x1={1135} y1={790} x2={1325} y2={706} stroke={COLORS.amberGlow} strokeWidth="2" opacity="0.6" />
          <rect x="1250" y="660" width="290" height="44" rx="10" fill="rgba(120, 53, 15, 0.94)" stroke={COLORS.amberGlow} strokeWidth="2" />
          <text x="1395" y="688" textAnchor="middle" fill="#FEF3C7" fontSize="17" fontWeight="800" fontFamily={FONT_MONO}>
            CROSSING GAP: 0.92 m
          </text>
        </svg>
      )}

      {/* AI Vision Laser Scan Sweep (f 238..295) */}
      {frame >= 238 && frame <= 300 && (
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: scanLineX,
            width: 8,
            background: `linear-gradient(180deg, transparent, ${COLORS.cyan}, transparent)`,
            boxShadow: `0 0 42px 12px ${COLORS.cyan}`,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Problem Narrative Subtitle Bar (f 0..355) */}
      {captionOpacity > 0.02 && (
        <div
          style={{
            position: "absolute",
            bottom: 24,
            left: "50%",
            transform: "translateX(-50%)",
            opacity: captionOpacity,
            background: "rgba(6, 11, 24, 0.88)",
            backdropFilter: "blur(12px)",
            border: `1.5px solid ${frame > 240 ? COLORS.red : COLORS.cardBorder}`,
            borderRadius: 16,
            padding: "14px 32px",
            maxWidth: 1240,
            textAlign: "center",
          }}
        >
          <span style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 23, fontWeight: 700 }}>
            {frame < 180
              ? "At unlit urban crossings, riders & pedestrians share dark lanes with fast-passing traffic."
              : frame < 245
              ? "Oncoming headlight bloom masks pedestrians while close-passes go completely unrecorded."
              : "Standard cameras miss near-misses & blind-spot crossings until fatal crashes show up a year later."}
          </span>
        </div>
      )}

      {/* Phase C: CoERS 2024 Kinetic Evidence Bento Overlay (f 360..515) */}
      {evidenceFade > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `rgba(5, 9, 20, ${0.78 * evidenceFade})`,
            backdropFilter: `blur(${8 * evidenceFade}px)`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            padding: "0 80px",
            opacity: evidenceFade,
          }}
        >
          <div
            style={{
              color: COLORS.amberGlow,
              fontFamily: FONT_MONO,
              fontSize: 18,
              fontWeight: 700,
              letterSpacing: "0.12em",
              marginBottom: 14,
            }}
          >
            NATIONAL ROAD SAFETY EVIDENCE  •  COERS 2024 DATA
          </div>
          <h2
            style={{
              color: COLORS.white,
              fontFamily: FONT_SANS,
              fontSize: 48,
              fontWeight: 900,
              margin: "0 0 42px 0",
              textAlign: "center",
            }}
          >
            India Loses Its Most Vulnerable Road Users After Dusk
          </h2>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, width: "100%", maxWidth: 1480 }}>
            <KpiStatCard
              value="46.2% + 20.6%"
              label="Two-Wheelers & Pedestrians"
              sublabel="Over 2/3 of total Indian road fatalities"
              accent={COLORS.amber}
              progress={sCard1}
              ringPct={66.8}
            />
            <KpiStatCard
              value="66.1%"
              label="Victims Aged 18–45"
              sublabel="Students, daily commuters & young workforce"
              accent={COLORS.red}
              progress={sCard2}
              ringPct={66.1}
            />
            <KpiStatCard
              value="Daytime-Only AI"
              label="Existing Tooling Gap"
              sublabel="Helmet ANPR ignores pedestrians & night glare"
              accent={COLORS.cyan}
              progress={sCard3}
            />
          </div>
        </div>
      )}

      {/* Phase D: Hero Title Transition into Live Repository Demo (f 505..600) */}
      {heroFade > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `radial-gradient(circle at 50% 48%, rgba(14, 28, 58, ${0.95 * heroFade}), rgba(5, 9, 20, ${0.98 * heroFade}))`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            opacity: heroFade,
            transform: `scale(${0.92 + heroSpring * 0.08})`,
          }}
        >
          <div
            style={{
              padding: "10px 24px",
              borderRadius: 999,
              border: `1.5px solid ${COLORS.cyan}66`,
              background: "rgba(56, 189, 248, 0.12)",
              color: COLORS.cyanGlow,
              fontFamily: FONT_MONO,
              fontSize: 18,
              fontWeight: 700,
              marginBottom: 22,
            }}
          >
            SOFTWARE-ONLY TRACK  •  PYTHON + SQL + YOLOv8 + OPENCV
          </div>

          <div
            style={{
              fontFamily: FONT_SANS,
              fontSize: 112,
              fontWeight: 900,
              letterSpacing: "-0.03em",
              background: `linear-gradient(135deg, ${COLORS.white} 20%, ${COLORS.cyanGlow} 60%, ${COLORS.amberGlow} 100%)`,
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              lineHeight: 1.05,
            }}
          >
            VRU-Pulse
          </div>

          <div
            style={{
              color: COLORS.amberGlow,
              fontFamily: FONT_MONO,
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: "0.14em",
              marginTop: 8,
            }}
          >
            V.R.U. = VULNERABLE ROAD USERS  •  PROACTIVE SAFETY HEARTBEAT
          </div>

          <div
            style={{
              color: COLORS.slate300,
              fontFamily: FONT_SANS,
              fontSize: 30,
              fontWeight: 600,
              marginTop: 18,
              textAlign: "center",
              maxWidth: 1080,
            }}
          >
            Turning existing CCTV & dashcam clips into calibrated near-miss, night-glare & crossing risk intelligence
          </div>

          <div
            style={{
              marginTop: 48,
              padding: "16px 34px",
              borderRadius: 14,
              background: COLORS.emerald,
              color: "#041E15",
              fontFamily: FONT_MONO,
              fontSize: 22,
              fontWeight: 800,
              boxShadow: `0 0 36px ${COLORS.emerald}66`,
            }}
          >
            LIVE REPOSITORY PROOF  →  run_app.bat
          </div>
        </div>
      )}
    </div>
  );
};
