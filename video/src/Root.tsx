import { Composition, Folder } from "remotion";
import { Promo } from "./Promo";
import { Cell } from "./scenes/Cell";
import { Count } from "./scenes/Count";
import { Explained } from "./scenes/Explained";
import { Gauntlet } from "./scenes/Gauntlet";
import { Grow } from "./scenes/Grow";
import { Intro } from "./scenes/Intro";
import { Network } from "./scenes/Network";
import { Outro } from "./scenes/Outro";
import { Trace } from "./scenes/Trace";
import { WhatIf } from "./scenes/WhatIf";

// The film and, for work in the Studio, each of its scenes on its own. The defaults below are
// for the Studio: render.mjs passes the counts and names read from the project.
export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Promo"
        component={Promo}
        durationInFrames={1944}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          music: true,
          modules: 22,
          reactions: 216,
          metabolites: 177,
          cases: 16,
          cellTypes: 7,
          names: ["Member 1", "Member 2", "Member 3", "Member 4"],
          needs: [
            "Ground rules",
            "ATP without oxygen",
            "Reducing power and ribose",
            "Burning pyruvate completely",
            "Turning electrons into ATP",
            "Another fuel",
            "Protein can be burned too, but nitrogen is toxic",
            "Where carbon and energy first come from",
            "Making glucose when fasting",
            "Storing and retrieving glucose",
            "Denser storage",
            "Growth and replication",
            "Division of labor",
          ],
        }}
      />
      <Folder name="Scenes">
        <Composition
          id="Intro"
          component={Intro}
          durationInFrames={144}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 0, duration: 144 }}
        />
        <Composition
          id="Network"
          component={Network}
          durationInFrames={180}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{
            at: 144,
            duration: 180,
            modules: 22,
            reactions: 216,
            metabolites: 177,
          }}
        />
        <Composition
          id="Explained"
          component={Explained}
          durationInFrames={216}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 324, duration: 216 }}
        />
        <Composition
          id="Grow"
          component={Grow}
          durationInFrames={360}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{
            at: 540,
            duration: 360,
            needs: [
              "Ground rules",
              "ATP without oxygen",
              "Reducing power and ribose",
              "Burning pyruvate completely",
              "Turning electrons into ATP",
              "Another fuel",
              "Protein can be burned too, but nitrogen is toxic",
              "Where carbon and energy first come from",
              "Making glucose when fasting",
              "Storing and retrieving glucose",
              "Denser storage",
              "Growth and replication",
              "Division of labor",
            ],
          }}
        />
        <Composition
          id="Trace"
          component={Trace}
          durationInFrames={180}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 900, duration: 180 }}
        />
        <Composition
          id="Count"
          component={Count}
          durationInFrames={144}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 1080, duration: 144 }}
        />
        <Composition
          id="Cell"
          component={Cell}
          durationInFrames={216}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 1224, duration: 216, cellTypes: 7 }}
        />
        <Composition
          id="WhatIf"
          component={WhatIf}
          durationInFrames={144}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 1440, duration: 144, cases: 16 }}
        />
        <Composition
          id="Gauntlet"
          component={Gauntlet}
          durationInFrames={216}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{ at: 1584, duration: 216 }}
        />
        <Composition
          id="Outro"
          component={Outro}
          durationInFrames={144}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{
            at: 1800,
            names: ["Member 1", "Member 2", "Member 3", "Member 4"],
          }}
        />
      </Folder>
    </>
  );
};
