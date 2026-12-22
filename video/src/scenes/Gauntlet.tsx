import type React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Backdrop } from "../Backdrop";
import { Gem } from "../Gem";
import { APPS, KERNEL } from "../gems";
import { Glove, GLOVE_W, KERNEL_RX, socketAt, SOCKET_RX } from "../Glove";
import { CLAMP, FONT, GRAD, IN_OUT, INK, OUT, SUB } from "../theme";

// The close, part one (216 frames, three bars). The five apps of the web app appear as their
// Dock icons and turn into gems; a gold glove rises; the gems fly into its five finger sockets
// one on each half beat; light runs from them into the back of the hand, where the kernel (the
// network every app reads) lights up; the glove glows, the fingers snap, the screen goes white.
// The Outro opens on that white with the QR code.
//
// Frames below are the scene's own (it starts at film frame `at`); the music (make_bgm.mjs) puts
// a chime on each landing (117 + 9i), a chord on the kernel (171) and the snap on 198.
export const GEMS_IN = 30; // icons start turning into gems
export const RISE = 56; // the gems move up and the glove rises
export const FLY = 93; // the first gem leaves; the others follow every 9 frames
export const FLIGHT = 24; // frames a gem takes to reach its socket
export const KERNEL_ON = 158; // the kernel lights up, full at 171
export const SNAP = 198; // the snap: the flash starts here
const STEP = 9;

// The glove on the screen: 1.1 times its drawing, centred, its top at y 250.
const G = 1.1;
const GLOVE_LEFT = 960 - (GLOVE_W / 2) * G;
const GLOVE_TOP = 250;
const toScreen = (x: number, y: number) => [GLOVE_LEFT + x * G, GLOVE_TOP + y * G] as const;

// The icons' row, first large in the middle, then small along the top.
const ROW_X = (i: number) => 960 + (i - 2) * 250;
const ROW_Y = 520;
const TOP_Y = 150;
const TILE = 168;
const BIG = 140; // gem width in the row
const SMALL = 92; // gem width along the top
// A gem's width when it sits in a socket: its outline (88 % of its box) just inside the socket.
const IN_SOCKET = ((2 * (SOCKET_RX - 3)) / 0.88) * G;
const IN_KERNEL = ((2 * (KERNEL_RX - 4)) / 0.88) * G;

const bezier = (t: number, a: number, c: number, b: number) => (1 - t) * (1 - t) * a + 2 * (1 - t) * t * c + t * t * b;

export const Gauntlet: React.FC<{ readonly at: number; readonly duration: number }> = ({ at, duration }) => {
  const frame = useCurrentFrame();
  // The snap: the thumb presses in, the middle finger folds down, the thumb springs back.
  const fold = interpolate(frame, [SNAP - 8, SNAP - 1], [0, 1], { ...CLAMP, easing: Easing.in(Easing.quad) });
  const thumb = interpolate(frame, [SNAP - 12, SNAP - 6, SNAP - 1, SNAP + 4], [0, 9, 9, -3], CLAMP);
  // Everything shakes a little more as the glow builds; none of it before the kernel lands.
  const amp = interpolate(frame, [182, SNAP], [0, 5], CLAMP);
  const shake = `${(amp * Math.sin(frame * 2.1)).toFixed(2)}px ${(amp * Math.cos(frame * 2.9)).toFixed(2)}px`;
  const glow = interpolate(frame, [171, SNAP - 2], [7, 26], CLAMP);
  const aura = interpolate(frame, [150, 171, SNAP - 2], [0, 0.45, 1], CLAMP);
  const kernelScreen = toScreen(socketAt("kernel").x, socketAt("kernel").y);
  const snapAt = toScreen(276, 300);

  return (
    <AbsoluteFill style={{ fontFamily: FONT, overflow: "hidden" }}>
      <Backdrop at={at} strength={1} />
      {/* The headline over the five icons. */}
      <div
        style={{
          position: "absolute",
          top: 150,
          width: "100%",
          textAlign: "center",
          fontSize: 92,
          fontWeight: 700,
          letterSpacing: "-0.03em",
          color: INK,
          whiteSpace: "nowrap",
          opacity: interpolate(frame, [4, 16, RISE - 6, RISE + 4], [0, 1, 1, 0], CLAMP),
          translate: interpolate(frame, [4, 22], ["0px 24px", "0px 0px"], { ...CLAMP, easing: OUT }),
        }}
      >
        Five apps.{" "}
        <span
          style={{
            background: GRAD.brand,
            backgroundClip: "text",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            color: "transparent",
          }}
        >
          One network.
        </span>
      </div>

      <AbsoluteFill style={{ translate: shake }}>
        {/* The glove rises from below. */}
        <div
          style={{
            position: "absolute",
            left: GLOVE_LEFT,
            top: GLOVE_TOP,
            opacity: interpolate(frame, [RISE + 2, RISE + 14], [0, 1], CLAMP),
            translate: interpolate(frame, [RISE + 2, RISE + 44], ["0px 760px", "0px 0px"], { ...CLAMP, easing: OUT }),
          }}
        >
          <Glove width={GLOVE_W * G} fold={fold} thumb={thumb} aura={aura} />
        </div>

        {/* Light from each app's socket to the kernel. */}
        <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          {APPS.map((gem, i) => {
            const s = socketAt(i, 0, 0);
            const [x, y] = toScreen(s.x, s.y);
            const len = Math.hypot(kernelScreen[0] - x, kernelScreen[1] - y);
            return (
              <line
                key={gem.key}
                x1={x}
                y1={y}
                x2={kernelScreen[0]}
                y2={kernelScreen[1]}
                stroke={gem.light}
                strokeWidth={7}
                strokeLinecap="round"
                strokeDasharray={len}
                strokeDashoffset={interpolate(frame, [146 + i * 2, 160 + i * 2], [len, 0], { ...CLAMP, easing: IN_OUT })}
                opacity={interpolate(frame, [146, 150, 168, 178], [0, 0.9, 0.9, 0], CLAMP)}
                style={{ filter: `drop-shadow(0 0 8px ${gem.base})` }}
              />
            );
          })}
        </svg>

        {/* The five apps: tile, then gem, then along the top, then into the glove. */}
        {APPS.map((gem, i) => {
          const start = FLY + i * STEP;
          const land = start + FLIGHT;
          const t = interpolate(frame, [start, land], [0, 1], { ...CLAMP, easing: IN_OUT });
          const up = interpolate(frame, [RISE, RISE + 30], [0, 1], { ...CLAMP, easing: OUT });
          const s = socketAt(i, fold, thumb);
          const [sx, sy] = toScreen(s.x, s.y);
          const rowX = ROW_X(i);
          const rowY = ROW_Y + (TOP_Y - ROW_Y) * up;
          const x = bezier(t, rowX, (rowX + sx) / 2, sx);
          const y = bezier(t, rowY, 40, sy);
          const width = t > 0 ? SMALL + (IN_SOCKET - SMALL) * t : BIG + (SMALL - BIG) * up;
          const pop = interpolate(frame, [i * 4, i * 4 + 14], [0, 1], { ...CLAMP, easing: Easing.bezier(0.34, 1.56, 0.64, 1) });
          const toGem = interpolate(frame, [GEMS_IN + i * 2, GEMS_IN + 14 + i * 2], [0, 1], { ...CLAMP, easing: OUT });
          return (
            <div key={gem.key}>
              {/* The app's tile, as in the Dock. */}
              <div
                style={{
                  position: "absolute",
                  left: rowX - TILE / 2,
                  top: ROW_Y - TILE / 2,
                  width: TILE,
                  height: TILE,
                  borderRadius: TILE * 0.225,
                  background: "#ffffff",
                  boxShadow: "0 18px 40px rgba(0, 0, 0, 0.12), inset 0 0 0 1px rgba(0, 0, 0, 0.06)",
                  display: "grid",
                  placeItems: "center",
                  opacity: pop * (1 - toGem),
                  scale: `${pop * (1 - 0.35 * toGem)}`,
                  rotate: `${45 * toGem}deg`,
                }}
              >
                <svg
                  viewBox="0 0 24 24"
                  width={TILE * 0.58}
                  height={TILE * 0.58}
                  fill="none"
                  stroke={gem.base}
                  strokeWidth={1.6}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ color: gem.base }}
                  dangerouslySetInnerHTML={{ __html: gem.icon }}
                />
              </div>
              <div
                style={{
                  position: "absolute",
                  left: rowX - 150,
                  top: ROW_Y + 104,
                  width: 300,
                  textAlign: "center",
                  fontSize: 36,
                  fontWeight: 600,
                  color: SUB,
                  opacity: interpolate(frame, [i * 4 + 6, i * 4 + 16, RISE - 4, RISE + 4], [0, 1, 1, 0], CLAMP),
                }}
              >
                {gem.name}
              </div>
              {/* The gem. */}
              <div
                style={{
                  position: "absolute",
                  left: x - width / 2,
                  top: y - (width * 1.2) / 2,
                  opacity: toGem,
                  scale: `${0.5 + 0.5 * toGem}`,
                  rotate: `${t * 360 + s.rot * t}deg`,
                }}
              >
                <Gem
                  gem={gem}
                  width={width}
                  glint={interpolate(frame, [GEMS_IN + 12 + i * 2, GEMS_IN + 28 + i * 2], [0, 1], CLAMP)}
                  glow={frame >= land ? glow : 4}
                  icon={interpolate(frame, [land - 6, land + 2], [1, 0.85], CLAMP)}
                  style={{ scale: `1 ${s.sy}` }}
                />
              </div>
              {/* A ring where it lands. */}
              <div
                style={{
                  position: "absolute",
                  left: sx - 100,
                  top: sy - 100,
                  width: 200,
                  height: 200,
                  borderRadius: "50%",
                  border: `6px solid ${gem.base}`,
                  opacity: interpolate(frame, [land, land + 2, land + 16], [0, 0.9, 0], CLAMP),
                  scale: `${interpolate(frame, [land, land + 16], [0.25, 1], { ...CLAMP, easing: OUT })}`,
                }}
              />
            </div>
          );
        })}

        {/* The kernel lights up in the back of the hand. */}
        <div
          style={{
            position: "absolute",
            left: kernelScreen[0] - IN_KERNEL / 2,
            top: kernelScreen[1] - (IN_KERNEL * 1.2) / 2,
            opacity: interpolate(frame, [KERNEL_ON, KERNEL_ON + 6], [0, 1], CLAMP),
            scale: `${interpolate(frame, [KERNEL_ON, KERNEL_ON + 13], [0.2, 1], { ...CLAMP, easing: Easing.bezier(0.34, 1.56, 0.64, 1) })}`,
          }}
        >
          <Gem
            gem={KERNEL}
            width={IN_KERNEL}
            glint={interpolate(frame, [KERNEL_ON + 8, KERNEL_ON + 22], [0, 1], CLAMP)}
            glow={interpolate(frame, [KERNEL_ON, 171, SNAP - 2], [30, 12, 30], CLAMP)}
          />
        </div>
        <div
          style={{
            position: "absolute",
            left: kernelScreen[0] - 160,
            top: kernelScreen[1] - 160,
            width: 320,
            height: 320,
            borderRadius: "50%",
            border: `8px solid ${KERNEL.base}`,
            opacity: interpolate(frame, [171, 173, 190], [0, 0.9, 0], CLAMP),
            scale: `${interpolate(frame, [171, 190], [0.3, 1], { ...CLAMP, easing: OUT })}`,
          }}
        />
      </AbsoluteFill>

      {/* The snap: a shock ring and sparks from the fingers, then white. */}
      <div
        style={{
          position: "absolute",
          left: snapAt[0] - 700,
          top: snapAt[1] - 700,
          width: 1400,
          height: 1400,
          borderRadius: "50%",
          border: `${interpolate(frame, [SNAP, SNAP + 14], [40, 4], CLAMP)}px solid #ffe39a`,
          opacity: interpolate(frame, [SNAP, SNAP + 2, SNAP + 14], [0, 1, 0.2], CLAMP),
          scale: `${interpolate(frame, [SNAP, SNAP + 14], [0.05, 1.6], { ...CLAMP, easing: OUT })}`,
        }}
      />
      {Array.from({ length: 16 }, (_, k) => {
        const a = (k / 16) * 2 * Math.PI + 0.2;
        const d = interpolate(frame, [SNAP, SNAP + 14], [0, 300 + 90 * (k % 3)], { ...CLAMP, easing: OUT });
        const color = [...APPS, KERNEL][k % 6].base;
        return (
          <div
            key={k}
            style={{
              position: "absolute",
              left: snapAt[0] + d * Math.cos(a) - 9,
              top: snapAt[1] + d * Math.sin(a) - 9,
              width: 18,
              height: 18,
              borderRadius: 4,
              rotate: "45deg",
              background: color,
              boxShadow: `0 0 16px ${color}`,
              opacity: interpolate(frame, [SNAP, SNAP + 2, SNAP + 14], [0, 1, 0], CLAMP),
            }}
          />
        );
      })}
      <AbsoluteFill
        style={{
          backgroundColor: "#ffffff",
          opacity: interpolate(frame, [SNAP + 1, SNAP + 8, duration], [0, 1, 1], CLAMP),
        }}
      />
    </AbsoluteFill>
  );
};
