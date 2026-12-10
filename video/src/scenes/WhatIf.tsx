import { Clip, Feature, Strong } from "../Feature";
import { GRAD } from "../theme";

// Ask what if: uncontrolled diabetes is chosen and its first steps are walked through.
export const WhatIf: React.FC<{
  readonly at: number;
  readonly duration: number;
  readonly cases: number;
}> = ({ at, duration, cases }) => {
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "Ask " }, { text: "what if", grad: true }, { text: "." }]}
      gradient={GRAD.whatIf}
      heroSize={190}
      sub={
        <span>
          <Strong>{cases}</Strong> diseases and drugs. See what speeds up, slows
          down or stops
        </span>
      }
    >
      <Clip name="whatif" />
    </Feature>
  );
};
