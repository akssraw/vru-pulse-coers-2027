import React from "react";
import { OffthreadVideo, Sequence, staticFile } from "remotion";
import { ImpactOutro } from "./ImpactOutro";
import { ProblemIntro } from "./ProblemIntro";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export type FullDemoProps = {
  hasMiddleClip?: boolean;
};

/**
 * Full 2:00 CoERS 2027 Submission Timeline (3600 frames @ 30fps):
 *   0:00 - 0:20 (0..600):    Animated Problem Intro (2D characters + 3D road)
 *   0:20 - 1:30 (600..2700): Live Repository Proof (public/working_demo_70s.mp4)
 *   1:30 - 2:00 (2700..3600): Animated Safety Impact, Architecture & Rule-01 Credits
 */
export const FullDemo2Min: React.FC<FullDemoProps> = ({ hasMiddleClip = false }) => {
  return (
    <div style={{ width: 1920, height: 1080, background: COLORS.bgDeep, position: "relative" }}>
      <Sequence from={0} durationInFrames={600}>
        <ProblemIntro />
      </Sequence>

      <Sequence from={600} durationInFrames={2100}>
        <div style={{ position: "relative", width: 1920, height: 1080, background: "#050914" }}>
          {hasMiddleClip ? (
            <>
              <OffthreadVideo
                src={staticFile("working_demo_70s.mp4")}
                style={{ width: "100%", height: "100%", objectFit: "contain" }}
              />
              <div
                style={{
                  position: "absolute",
                  top: 22,
                  right: 34,
                  background: "rgba(6, 11, 24, 0.85)",
                  border: `1.5px solid ${COLORS.emerald}`,
                  color: COLORS.emeraldGlow,
                  fontFamily: FONT_MONO,
                  fontSize: 15,
                  fontWeight: 700,
                  padding: "8px 18px",
                  borderRadius: 999,
                }}
              >
                LIVE REPOSITORY EXECUTION • run_app.bat
              </div>
            </>
          ) : (
            <div
              style={{
                width: "100%",
                height: "100%",
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                alignItems: "center",
                border: `4px dashed ${COLORS.cyan}66`,
                boxSizing: "border-box",
                padding: 80,
                textAlign: "center",
              }}
            >
              <div style={{ color: COLORS.emeraldGlow, fontFamily: FONT_MONO, fontSize: 22, fontWeight: 700 }}>
                0:20 – 1:30 • 70s RULE-03 LIVE REPO RECORDING SLOT
              </div>
              <div style={{ color: COLORS.white, fontFamily: FONT_SANS, fontSize: 44, fontWeight: 900, marginTop: 18 }}>
                Drop your 70-sec Streamlit recording as demo_video/public/working_demo_70s.mp4
              </div>
              <div style={{ color: COLORS.slate300, fontFamily: FONT_MONO, fontSize: 22, marginTop: 22 }}>
                Run: npm run render:full -- --props=&#123;&quot;hasMiddleClip&quot;:true&#125;
              </div>
            </div>
          )}
        </div>
      </Sequence>

      <Sequence from={2700} durationInFrames={900}>
        <ImpactOutro />
      </Sequence>
    </div>
  );
};
