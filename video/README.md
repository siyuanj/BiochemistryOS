# Opening film

A film of about one minute that opens the class presentation, in the style of a product
launch film: the name, seven features of the network shown by recordings of the web app
itself, and the close with our names. It works with the sound off: everything is said in
pictures and words, and the music is quiet.

Made with [Remotion](https://www.remotion.dev) (React components rendered frame by frame).

## Make it

```console
python3 ../tools/build.py        # web/data.js must be current
npm install
node ../tools/promo_clips.mjs    # records public/clips/*.mp4 from the web app (about 2 minutes)
node render.mjs                  # writes ../dist/video/BiochemistryOS-promo.mp4 and -silent.mp4
```

`npm run dev` opens the film in the Remotion Studio for preview and editing.

## What is where

| File | What it does |
|---|---|
| `../tools/promo_clips.mjs` | Drives the web app in headless Chrome with a drawn pointer and records it frame by frame on a clock it controls, so the app's own animations are smooth and each click lands on a chosen frame |
| `make_bgm.mjs` | Synthesizes the music (`public/bgm.wav`): 100 BPM, so a beat is 18 frames and a bar 72 |
| `render.mjs` | Checks the clips, reads the counts and names from the project (`../tools/facts.mjs`), renders both films |
| `src/Promo.tsx` | The timeline: nine scenes, each a whole or half number of bars long |
| `src/Feature.tsx` | The shape every feature scene shares: headline, then the app's screen with its clip |
| `src/scenes/` | One file per scene |
| `src/theme.ts`, `src/Backdrop.tsx` | Colors, type, easing; the drifting backdrop |

The clips, the music and `props.local.json` (it holds our names) are not in Git: the
scripts make them again. Changing a scene's length means changing its clip's length in
`../tools/promo_clips.mjs` and in `render.mjs` too; `render.mjs` refuses to render when they disagree.
