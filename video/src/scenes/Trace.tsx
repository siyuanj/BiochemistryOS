import { Clip, Feature, Strong } from "../Feature";
import { GRAD } from "../theme";

// Trace every atom: the labeled carbon of [1-14C]glucose spreads through the network.
export const Trace: React.FC<{
  readonly at: number;
  readonly duration: number;
}> = ({ at, duration }) => {
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "Trace", grad: true }, { text: " every atom." }]}
      gradient={GRAD.trace}
      heroSize={176}
      sub={
        <span>
          Follow a{" "}
          <Strong>
            <sup style={{ fontSize: "0.62em" }}>14</sup>C
          </Strong>{" "}
          label from glucose, step by step
        </span>
      }
    >
      <Clip name="trace" />
    </Feature>
  );
};
