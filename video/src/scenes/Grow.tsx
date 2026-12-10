import { interpolate, useCurrentFrame } from "remotion";
import { Clip, CLIP_AT, Feature, Strong } from "../Feature";
import { CLAMP, GRAD } from "../theme";

// Frames of the clip at which Next is clicked (tools/promo_clips.mjs, clip "grow"): two beats
// apart at first, then one click on every beat.
const CLICKS = [26, 62, 98, 134, 152, 170, 188, 206, 224, 242, 260, 278];

// Watch it grow: from the ground rules through every step; the app moves its camera to what
// each step adds, and the supporting line names the need that step answers.
export const Grow: React.FC<{
  readonly at: number;
  readonly duration: number;
  readonly needs: readonly string[];
}> = ({ at, duration, needs }) => {
  const frame = useCurrentFrame();
  const step = CLICKS.filter((c) => c + CLIP_AT <= frame).length;
  const since = step === 0 ? 99 : frame - (CLICKS[step - 1] + CLIP_AT);
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "Watch it " }, { text: "grow", grad: true }, { text: "." }]}
      gradient={GRAD.grow}
      heroSize={190}
      sub={
        <span>
          Each pathway answers a need:{" "}
          <span
            style={{
              opacity: interpolate(since, [0, 5], [0, 1], CLAMP),
            }}
          >
            <Strong>{needs[Math.min(step, needs.length - 1)]}</Strong>
          </span>
        </span>
      }
    >
      <Clip name="grow" />
    </Feature>
  );
};
