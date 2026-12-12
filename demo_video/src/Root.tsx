import React from "react";
import { Composition } from "remotion";
import { FullDemo2Min } from "./scenes/FullDemo2Min";
import { ImpactOutro } from "./scenes/ImpactOutro";
import { ProblemIntro } from "./scenes/ProblemIntro";
import { FPS, HEIGHT, WIDTH } from "./theme";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="ProblemIntro"
        component={ProblemIntro}
        durationInFrames={600}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="ImpactOutro"
        component={ImpactOutro}
        durationInFrames={900}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="FullDemo2Min"
        component={FullDemo2Min}
        durationInFrames={3600}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ hasMiddleClip: false }}
      />
    </>
  );
};
