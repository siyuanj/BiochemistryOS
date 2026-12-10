import { interpolate, useCurrentFrame } from "remotion";
import { Clip, Feature, SETTLED } from "../Feature";
import { CLAMP, GRAD, INK, OUT } from "../theme";

// One network: the system starts and shows the whole map; two hub metabolites are clicked and
// the map keeps what each connects to. The three counts run up under the headline.
export const Network: React.FC<{
  readonly at: number;
  readonly duration: number;
  readonly modules: number;
  readonly reactions: number;
  readonly metabolites: number;
}> = ({ at, duration, modules, reactions, metabolites }) => {
  const frame = useCurrentFrame();
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "One " }, { text: "network", grad: true }, { text: "." }]}
      gradient={GRAD.brand}
      heroSize={190}
      sub={
        <span style={{ fontVariantNumeric: "tabular-nums" }}>
          <span style={{ color: INK, fontWeight: 600 }}>
            {Math.round(interpolate(frame, [SETTLED - 6, SETTLED + 26], [0, modules], { ...CLAMP, easing: OUT }))}
          </span>{" "}
          modules{" "}
          <span style={{ color: INK, fontWeight: 600 }}>
            {Math.round(interpolate(frame, [SETTLED - 6, SETTLED + 30], [0, reactions], { ...CLAMP, easing: OUT }))}
          </span>{" "}
          reactions{" "}
          <span style={{ color: INK, fontWeight: 600 }}>
            {Math.round(interpolate(frame, [SETTLED - 6, SETTLED + 34], [0, metabolites], { ...CLAMP, easing: OUT }))}
          </span>{" "}
          metabolites
        </span>
      }
    >
      <Clip name="network" />
    </Feature>
  );
};
