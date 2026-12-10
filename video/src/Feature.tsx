import type React from "react";
import { Video } from "@remotion/media";
import {
  AbsoluteFill,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Backdrop } from "./Backdrop";
import { CLAMP, FONT, INK, OUT, SUB } from "./theme";

// A feature scene, the film's repeated shape: the headline alone and large, then it moves to
// the top while the app's screen rises under it and a supporting line appears; a quick fade
// to the backdrop at the end, so that scenes join without a visible cut.
export const HERO = 30; // frames the headline has the frame to itself
export const MOVE = 22; // frames the headline takes to move up
export const SETTLED = HERO + MOVE;
const TOP_SIZE = 84; // headline size once it is at the top
const SCREEN = { left: 240, top: 232, width: 1440, height: 810 };

export type Part = { readonly text: string; readonly grad?: boolean };

export const Feature: React.FC<{
  readonly at: number;
  readonly duration: number;
  readonly headline: readonly Part[];
  readonly gradient: string;
  readonly heroSize: number;
  readonly sub: React.ReactNode;
  readonly children: React.ReactNode;
}> = ({ at, duration, headline, gradient, heroSize, sub, children }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Backdrop at={at} strength={0.55} />
      <AbsoluteFill
        style={{
          opacity: interpolate(frame, [duration - 9, duration - 1], [1, 0], CLAMP),
        }}
      >
        <div
          style={{
            position: "absolute",
            ...SCREEN,
            opacity: interpolate(frame, [HERO + 2, HERO + MOVE], [0, 1], CLAMP),
            translate: interpolate(
              frame,
              [HERO, SETTLED + 10],
              ["0px 180px", "0px 0px"],
              { ...CLAMP, easing: OUT },
            ),
            scale: interpolate(frame, [HERO, SETTLED + 10], [0.93, 1], {
              ...CLAMP,
              easing: OUT,
            }),
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              borderRadius: 22,
              overflow: "hidden",
              backgroundColor: "#ffffff",
              boxShadow:
                "0 0 0 1px rgba(0, 0, 0, 0.09), 0 44px 90px -24px rgba(20, 30, 70, 0.30), 0 18px 36px -18px rgba(20, 30, 70, 0.22)",
            }}
          >
            {children}
          </div>
        </div>
        <AbsoluteFill
          style={{
            alignItems: "center",
            justifyContent: "center",
            translate: interpolate(
              frame,
              [HERO, SETTLED],
              ["0px 0px", "0px -438px"],
              { ...CLAMP, easing: OUT },
            ),
            scale: interpolate(frame, [HERO, SETTLED], [1, TOP_SIZE / heroSize], {
              ...CLAMP,
              easing: OUT,
            }),
          }}
        >
          <div
            style={{
              fontSize: heroSize,
              fontWeight: 700,
              color: INK,
              whiteSpace: "nowrap",
              letterSpacing: `${interpolate(frame, [0, 18], [0.02, -0.035], { ...CLAMP, easing: OUT })}em`,
              opacity: interpolate(frame, [0, 9], [0, 1], CLAMP),
              filter: `blur(${interpolate(frame, [0, 11], [16, 0], CLAMP)}px)`,
              translate: interpolate(frame, [0, 16], ["0px 44px", "0px 0px"], {
                ...CLAMP,
                easing: OUT,
              }),
            }}
          >
            {headline.map((p) =>
              p.grad ? (
                <span
                  key={p.text}
                  style={{
                    background: gradient,
                    backgroundClip: "text",
                    WebkitBackgroundClip: "text",
                    WebkitTextFillColor: "transparent",
                    color: "transparent",
                  }}
                >
                  {p.text}
                </span>
              ) : (
                <span key={p.text}>{p.text}</span>
              ),
            )}
          </div>
        </AbsoluteFill>
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: 152,
            height: 56,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 38,
            fontWeight: 500,
            color: SUB,
            whiteSpace: "nowrap",
            opacity: interpolate(frame, [SETTLED - 8, SETTLED + 8], [0, 1], CLAMP),
            translate: interpolate(
              frame,
              [SETTLED - 8, SETTLED + 10],
              ["0px 14px", "0px 0px"],
              { ...CLAMP, easing: OUT },
            ),
          }}
        >
          {sub}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// A dark word inside the gray supporting line.
export const Strong: React.FC<{ readonly children: React.ReactNode }> = ({
  children,
}) => <span style={{ color: INK, fontWeight: 600 }}>{children}</span>;

// A recording of the app (public/clips/, made by tools/promo_clips.mjs), filling the screen.
// Every clip starts CLIP_AT frames into its scene, just before the screen comes up, and is as
// long as the rest of the scene.
export const CLIP_AT = 28;
export const Clip: React.FC<{
  readonly name: string;
  readonly style?: React.CSSProperties;
}> = ({ name, style }) => {
  const { fps } = useVideoConfig();
  return (
    <Video
      src={staticFile(`clips/${name}.mp4`)}
      from={CLIP_AT}
      premountFor={fps}
      muted
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width: "100%",
        height: "100%",
        ...style,
      }}
    />
  );
};
