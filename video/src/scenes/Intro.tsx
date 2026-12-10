import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Backdrop } from "../Backdrop";
import { CLAMP, FONT, GRAD, OUT, SUB } from "../theme";

// The name: a small "Introducing", then the name large in the brand gradient, then one line
// saying what it is.
export const Intro: React.FC<{ readonly at: number; readonly duration: number }> = ({
  at,
  duration,
}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Backdrop at={at} strength={1} />
      <AbsoluteFill
        style={{
          alignItems: "center",
          justifyContent: "center",
          opacity: interpolate(frame, [duration - 9, duration - 1], [1, 0], CLAMP),
        }}
      >
        <div
          style={{
            position: "absolute",
            fontSize: 44,
            fontWeight: 600,
            color: SUB,
            letterSpacing: "0.02em",
            opacity: interpolate(frame, [6, 16, 36, 46], [0, 1, 1, 0], CLAMP),
            translate: interpolate(frame, [6, 20], ["0px 16px", "0px 0px"], {
              ...CLAMP,
              easing: OUT,
            }),
          }}
        >
          Introducing
        </div>
        <div
          style={{
            fontSize: 210,
            fontWeight: 700,
            lineHeight: 1.15,
            whiteSpace: "nowrap",
            background: GRAD.brand,
            backgroundSize: "180% 100%",
            backgroundPosition: `${interpolate(frame, [44, duration], [100, 0], CLAMP)}% 0%`,
            backgroundClip: "text",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            color: "transparent",
            letterSpacing: `${interpolate(frame, [44, 70], [0.02, -0.04], { ...CLAMP, easing: OUT })}em`,
            opacity: interpolate(frame, [44, 56], [0, 1], CLAMP),
            filter: `blur(${interpolate(frame, [44, 60], [22, 0], CLAMP)}px)`,
            scale: interpolate(frame, [44, 84], [1.1, 1], { ...CLAMP, easing: OUT }),
            translate: interpolate(frame, [80, 98], ["0px 0px", "0px -34px"], {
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
            top: 640,
            fontSize: 46,
            fontWeight: 500,
            color: SUB,
            whiteSpace: "nowrap",
            opacity: interpolate(frame, [84, 98], [0, 1], CLAMP),
            translate: interpolate(frame, [84, 102], ["0px 18px", "0px 0px"], {
              ...CLAMP,
              easing: OUT,
            }),
          }}
        >
          Part II metabolism as one network you can explore
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
