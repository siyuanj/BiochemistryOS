import { Audio } from "@remotion/media";
import { AbsoluteFill, Series, staticFile, useVideoConfig } from "remotion";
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
import type { Facts } from "./theme";

// The opening film: the name, seven features shown by recordings of the app itself, the close
// (the five apps become gems in a glove, a snap, the QR code). 1944 frames at 30 fps (64.8 s). Scene lengths are whole or half bars of the music (72 frames
// a bar), so every scene starts on a beat; each scene's `at` is the frame it starts on, and
// each feature's clip is its length minus 28 frames (tools/promo_clips.mjs; render.mjs checks).
// The film says everything in pictures and words: with `music` off it is complete.
export const Promo: React.FC<Facts> = ({
  music,
  modules,
  reactions,
  metabolites,
  cases,
  cellTypes,
  names,
  needs,
}) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: "#fbfbfd" }}>
      {music ? <Audio src={staticFile("bgm.wav")} premountFor={fps} /> : null}
      <Series>
        <Series.Sequence name="Intro" durationInFrames={144} premountFor={fps}>
          <Intro at={0} duration={144} />
        </Series.Sequence>
        <Series.Sequence name="One network" durationInFrames={180} premountFor={fps}>
          <Network
            at={144}
            duration={180}
            modules={modules}
            reactions={reactions}
            metabolites={metabolites}
          />
        </Series.Sequence>
        <Series.Sequence name="Every reaction, explained" durationInFrames={216} premountFor={fps}>
          <Explained at={324} duration={216} />
        </Series.Sequence>
        <Series.Sequence name="Watch it grow" durationInFrames={360} premountFor={fps}>
          <Grow at={540} duration={360} needs={needs} />
        </Series.Sequence>
        <Series.Sequence name="Trace every atom" durationInFrames={180} premountFor={fps}>
          <Trace at={900} duration={180} />
        </Series.Sequence>
        <Series.Sequence name="It does the math" durationInFrames={144} premountFor={fps}>
          <Count at={1080} duration={144} />
        </Series.Sequence>
        <Series.Sequence name="Inside the cell" durationInFrames={216} premountFor={fps}>
          <Cell at={1224} duration={216} cellTypes={cellTypes} />
        </Series.Sequence>
        <Series.Sequence name="Ask what if" durationInFrames={144} premountFor={fps}>
          <WhatIf at={1440} duration={144} cases={cases} />
        </Series.Sequence>
        <Series.Sequence name="Gauntlet" durationInFrames={216} premountFor={fps}>
          <Gauntlet at={1584} duration={216} />
        </Series.Sequence>
        <Series.Sequence name="Outro" durationInFrames={144} premountFor={fps}>
          <Outro at={1800} names={names} />
        </Series.Sequence>
      </Series>
    </AbsoluteFill>
  );
};
