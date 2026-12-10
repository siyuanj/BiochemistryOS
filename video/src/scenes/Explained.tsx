import { interpolate, useCurrentFrame } from "remotion";
import { Clip, Feature } from "../Feature";
import { CLAMP, GRAD, IN_OUT } from "../theme";

// Every reaction, explained: PFK-1 is clicked, its Details window opens, is enlarged and
// scrolled to the equation in structures and the regulation. Once the window fills the
// screen the picture moves in on its left side, where the text is.
export const Explained: React.FC<{
  readonly at: number;
  readonly duration: number;
}> = ({ at, duration }) => {
  const frame = useCurrentFrame();
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "Every reaction, " }, { text: "explained", grad: true }, { text: "." }]}
      gradient={GRAD.count}
      heroSize={124}
      sub="Word roots · Structures · Regulation · Textbook pages"
    >
      <Clip
        name="explain"
        style={{
          transformOrigin: "0% 42%",
          scale: interpolate(frame, [106, 136], [1, 1.34], {
            ...CLAMP,
            easing: IN_OUT,
          }),
        }}
      />
    </Feature>
  );
};
