import { Clip, Feature, Strong } from "../Feature";
import { GRAD } from "../theme";

// Inside the cell: from one cell type to the next, then into the hepatocyte's mitochondrion.
export const Cell: React.FC<{
  readonly at: number;
  readonly duration: number;
  readonly cellTypes: number;
}> = ({ at, duration, cellTypes }) => {
  return (
    <Feature
      at={at}
      duration={duration}
      headline={[{ text: "Inside the " }, { text: "cell", grad: true }, { text: "." }]}
      gradient={GRAD.cell}
      heroSize={184}
      sub={
        <span>
          <Strong>{cellTypes}</Strong> cell types. Every reaction where it happens
        </span>
      }
    >
      <Clip name="cell" />
    </Feature>
  );
};
