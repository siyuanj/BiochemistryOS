import { interpolate, useCurrentFrame } from "remotion";
import { Clip, Feature, Strong } from "../Feature";
import { CLAMP, GRAD, IN_OUT } from "../theme";

// It does the math: the Energy tab, then the complete oxidation of glucose; the app shows the
// route and its ATP account, and the picture moves in on the account.
export const Count: React.FC<{
  readonly at: number;
  readonly duration: number;
}> = ({ at, duration }) => {
  const frame = useCurrentFrame();
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "It does the " }, { text: "math", grad: true }, { text: "." }]}
      gradient={GRAD.count}
      heroSize={176}
      sub={
        <span>
          Glucose → 6 CO<sub style={{ fontSize: "0.62em" }}>2</sub>:{" "}
          <Strong>30–32 ATP</Strong>, summed from the network
        </span>
      }
    >
      <Clip
        name="count"
        style={{
          transformOrigin: "100% 46%",
          scale: interpolate(frame, [88, 118], [1, 1.22], {
            ...CLAMP,
            easing: IN_OUT,
          }),
        }}
      />
    </Feature>
  );
};
