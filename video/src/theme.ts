import { Easing } from "remotion";

// The film's look: Apple's light product-film style. System font (SF Pro on macOS, where the
// film is rendered), near-black type on off-white, one gradient word per headline.
export const FONT =
  '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Helvetica Neue", "PingFang SC", Arial, sans-serif';
export const INK = "#1d1d1f";
export const SUB = "#6e6e73";
export const PAPER = "#fbfbfd";

export const GRAD = {
  brand: "linear-gradient(90deg, #0071e3 0%, #7d4dff 52%, #ff2d78 100%)",
  grow: "linear-gradient(90deg, #00a85a 0%, #0a84ff 100%)",
  trace: "linear-gradient(90deg, #ff2d78 0%, #ff7a00 100%)",
  count: "linear-gradient(90deg, #ff9500 0%, #ff3b30 100%)",
  cell: "linear-gradient(90deg, #00a3a3 0%, #0071e3 100%)",
  whatIf: "linear-gradient(90deg, #7d4dff 0%, #ff2d78 100%)",
} as const;

export const OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);
export const CLAMP = {
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
} as const;

// The music is 100 BPM: one beat is 18 frames at 30 fps, one bar 72 (make_bgm.mjs).
export const FPS = 30;
export const BEAT = 18;
export const BAR = 72;

// What the film reads from the project at render time (render.mjs); Root.tsx holds defaults.
export type Facts = {
  readonly music: boolean;
  readonly modules: number;
  readonly reactions: number;
  readonly metabolites: number;
  readonly cases: number;
  readonly cellTypes: number;
  readonly names: readonly string[];
  readonly needs: readonly string[];
};
