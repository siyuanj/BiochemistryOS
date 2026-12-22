import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Backdrop } from "../Backdrop";
import { APPS, KERNEL } from "../gems";
import { CLAMP, FONT, GRAD, INK, OUT, SUB } from "../theme";

// The close, part two: it opens on the white of the snap (scenes/Gauntlet.tsx), and the QR
// code pops out with the six gems' sparks; on the left the name, the four of us, the course
// and the address. The last frame is held, so the film can stop on it.
// public/qr.png is copied from docs/media/qr.png by render.mjs.
const CARD = { left: 1290, top: 250, width: 460, padding: 40 };
const BACK = Easing.bezier(0.34, 1.56, 0.64, 1); // a little past, then back: the pop

export const Outro: React.FC<{
  readonly at: number;
  readonly names: readonly string[];
}> = ({ at, names }) => {
  const frame = useCurrentFrame();
  const cx = CARD.left + CARD.width / 2;
  const cy = CARD.top + CARD.width / 2 + 30;
  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Backdrop at={at} strength={1} />
      {/* Sparks in the six gems' colours, out from behind the card. */}
      {Array.from({ length: 18 }, (_, k) => {
        const a = (k / 18) * 2 * Math.PI + 0.35;
        const d = interpolate(frame, [3, 30], [60, 330 + 70 * (k % 3)], { ...CLAMP, easing: OUT });
        const color = [...APPS, KERNEL][k % 6].base;
        return (
          <div
            key={k}
            style={{
              position: "absolute",
              left: cx + d * Math.cos(a) - 10,
              top: cy + d * Math.sin(a) - 10,
              width: 20,
              height: 20,
              borderRadius: 4,
              rotate: "45deg",
              background: color,
              boxShadow: `0 0 14px ${color}`,
              opacity: interpolate(frame, [3, 6, 24, 34], [0, 1, 0.8, 0], CLAMP),
            }}
          />
        );
      })}
      {/* The QR code on a white card. */}
      <div
        style={{
          position: "absolute",
          left: CARD.left,
          top: CARD.top,
          width: CARD.width,
          padding: CARD.padding,
          boxSizing: "border-box",
          borderRadius: 40,
          background: "#ffffff",
          boxShadow: "0 30px 80px rgba(0, 0, 0, 0.16), inset 0 0 0 1px rgba(0, 0, 0, 0.05)",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 18,
          opacity: interpolate(frame, [2, 6], [0, 1], CLAMP),
          scale: `${interpolate(frame, [2, 24], [0.2, 1], { ...CLAMP, easing: BACK })}`,
          rotate: `${interpolate(frame, [2, 24], [-12, 0], { ...CLAMP, easing: OUT })}deg`,
        }}
      >
        <Img src={staticFile("qr.png")} style={{ width: CARD.width - 2 * CARD.padding, height: CARD.width - 2 * CARD.padding }} />
        <div style={{ fontSize: 32, fontWeight: 600, color: SUB, whiteSpace: "nowrap" }}>Scan to open</div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 170,
          top: 300,
          fontSize: 128,
          fontWeight: 700,
          lineHeight: 1.15,
          whiteSpace: "nowrap",
          background: GRAD.brand,
          backgroundClip: "text",
          WebkitBackgroundClip: "text",
          WebkitTextFillColor: "transparent",
          color: "transparent",
          letterSpacing: `${interpolate(frame, [10, 36], [0.01, -0.04], { ...CLAMP, easing: OUT })}em`,
          opacity: interpolate(frame, [10, 22], [0, 1], CLAMP),
          filter: `blur(${interpolate(frame, [10, 24], [18, 0], CLAMP)}px)`,
          translate: interpolate(frame, [10, 32], ["0px 40px", "0px 0px"], { ...CLAMP, easing: OUT }),
        }}
      >
        BiochemistryOS
      </div>
      <div
        style={{
          position: "absolute",
          left: 174,
          top: 520,
          display: "flex",
          gap: 54,
          fontSize: 52,
          fontWeight: 600,
          color: INK,
          whiteSpace: "nowrap",
        }}
      >
        {names.map((name, i) => (
          <span
            key={name}
            style={{
              opacity: interpolate(frame, [30 + i * 5, 42 + i * 5], [0, 1], CLAMP),
              translate: interpolate(frame, [30 + i * 5, 48 + i * 5], ["0px 20px", "0px 0px"], {
                ...CLAMP,
                easing: OUT,
              }),
            }}
          >
            {name}
          </span>
        ))}
      </div>
      <div
        style={{
          position: "absolute",
          left: 174,
          top: 626,
          fontSize: 36,
          fontWeight: 500,
          color: SUB,
          whiteSpace: "nowrap",
          opacity: interpolate(frame, [58, 72], [0, 1], CLAMP),
        }}
      >
        Biochemistry II · Comprehensive Homework
      </div>
      <div
        style={{
          position: "absolute",
          left: 174,
          top: 770,
          fontSize: 34,
          fontWeight: 600,
          color: INK,
          whiteSpace: "nowrap",
          opacity: interpolate(frame, [70, 84], [0, 1], CLAMP),
        }}
      >
        siyuanj.github.io/BiochemistryOS
      </div>
      {/* The white of the snap clears. */}
      <AbsoluteFill
        style={{
          backgroundColor: "#ffffff",
          opacity: interpolate(frame, [0, 16], [1, 0], { ...CLAMP, easing: OUT }),
        }}
      />
    </AbsoluteFill>
  );
};
