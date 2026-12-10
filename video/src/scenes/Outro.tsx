import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Backdrop } from "../Backdrop";
import { CLAMP, FONT, GRAD, INK, OUT, SUB } from "../theme";

// The close: the name again, the four of us, the course and where to open it. The last frame
// is held, so the film can stop on it.
export const Outro: React.FC<{
  readonly at: number;
  readonly names: readonly string[];
}> = ({ at, names }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Backdrop at={at} strength={1} />
      <AbsoluteFill style={{ alignItems: "center" }}>
        <div
          style={{
            position: "absolute",
            top: 250,
            fontSize: 170,
            fontWeight: 700,
            lineHeight: 1.15,
            whiteSpace: "nowrap",
            background: GRAD.brand,
            backgroundClip: "text",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            color: "transparent",
            letterSpacing: `${interpolate(frame, [0, 26], [0.01, -0.04], { ...CLAMP, easing: OUT })}em`,
            opacity: interpolate(frame, [0, 12], [0, 1], CLAMP),
            filter: `blur(${interpolate(frame, [0, 14], [18, 0], CLAMP)}px)`,
            translate: interpolate(frame, [0, 22], ["0px 40px", "0px 0px"], {
              ...CLAMP,
              easing: OUT,
            }),
          }}
        >
          BiochemistryOS
        </div>
        <div
          style={{
            position: "absolute",
            top: 520,
            display: "flex",
            gap: 64,
            fontSize: 54,
            fontWeight: 600,
            color: INK,
            whiteSpace: "nowrap",
          }}
        >
          {names.map((name, i) => (
            <span
              key={name}
              style={{
                opacity: interpolate(frame, [26 + i * 5, 38 + i * 5], [0, 1], CLAMP),
                translate: interpolate(
                  frame,
                  [26 + i * 5, 44 + i * 5],
                  ["0px 20px", "0px 0px"],
                  { ...CLAMP, easing: OUT },
                ),
              }}
            >
              {name}
            </span>
          ))}
        </div>
        <div
          style={{
            position: "absolute",
            top: 640,
            fontSize: 36,
            fontWeight: 500,
            color: SUB,
            whiteSpace: "nowrap",
            opacity: interpolate(frame, [56, 70], [0, 1], CLAMP),
          }}
        >
          Biochemistry II · Comprehensive Homework
        </div>
        <div
          style={{
            position: "absolute",
            top: 880,
            fontSize: 32,
            fontWeight: 500,
            color: SUB,
            whiteSpace: "nowrap",
            opacity: interpolate(frame, [70, 84], [0, 1], CLAMP),
          }}
        >
          siyuanj.github.io/biochem-metabolic-network
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
