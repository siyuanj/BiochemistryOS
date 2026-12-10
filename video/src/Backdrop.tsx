import { AbsoluteFill, useCurrentFrame } from "remotion";
import { PAPER } from "./theme";

// Off-white with three soft patches of color that drift slowly. `at` is the frame of the film
// at which the scene starts, so the patches do not jump at a cut.
export const Backdrop: React.FC<{
  readonly at: number;
  readonly strength?: number;
}> = ({ at, strength = 1 }) => {
  const f = useCurrentFrame() + at;
  return (
    <AbsoluteFill style={{ backgroundColor: PAPER, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          width: 1500,
          height: 1500,
          left: -420 + 90 * Math.sin(f * 0.011),
          top: -760 + 60 * Math.cos(f * 0.009),
          background: `radial-gradient(closest-side, rgba(0, 113, 227, ${0.2 * strength}), rgba(0, 113, 227, 0))`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 1400,
          height: 1400,
          left: 900 + 110 * Math.cos(f * 0.008 + 1.2),
          top: -700 + 70 * Math.sin(f * 0.012 + 0.6),
          background: `radial-gradient(closest-side, rgba(125, 77, 255, ${0.17 * strength}), rgba(125, 77, 255, 0))`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 1300,
          height: 1300,
          left: 360 + 140 * Math.sin(f * 0.007 + 2.1),
          top: 560 + 50 * Math.cos(f * 0.01 + 1.7),
          background: `radial-gradient(closest-side, rgba(255, 45, 120, ${0.1 * strength}), rgba(255, 45, 120, 0))`,
        }}
      />
    </AbsoluteFill>
  );
};
