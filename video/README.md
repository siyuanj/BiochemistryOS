# Opening film

A film of 64.8 seconds that opens the class presentation, in the style of a product
launch film: the name, seven features of the network shown by recordings of the web app
itself, and the close: the five apps turn into gems that fly into a gold glove, the kernel
lights up in the back of the hand, the fingers snap, and the QR code pops out with our names. It works with the sound off: everything is said in
pictures and words, and the music is quiet.

Made with [Remotion](https://www.remotion.dev) (React components rendered frame by frame).

The [Blender workflow](iw/README.md) covers the current 9.6-second close-up cut (faster gem landings, a push into the snapping fingers), the armor cut it is built from and the earlier 12-second classroom cut. All keep the continuous 3D pullback and the independently animated wrist.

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
| `make_bgm.mjs` | Synthesizes the music (`public/bgm.wav`): 100 BPM, so a beat is 18 frames and a bar 72; a chime for each gem, a chord for the kernel and the snap in the close |
| `render.mjs` | Checks the clips, makes the music, copies the QR code from `../docs/media/qr.png`, reads the counts and names from the project (`../tools/facts.mjs`), renders both films |
| `src/Promo.tsx` | The timeline: ten scenes, each a whole or half number of bars long |
| `src/Feature.tsx` | The shape every feature scene shares: headline, then the app's screen with its clip |
| `src/scenes/` | One file per scene; `Gauntlet.tsx` and `Outro.tsx` are the close |
| `src/Glove.tsx`, `src/Gem.tsx`, `src/gems.ts` | The glove (our own drawing, no borrowed artwork), the cut gem, and the five apps' colors and Dock icons (copied from `../web/app.js`) plus the kernel |
| `src/theme.ts`, `src/Backdrop.tsx` | Colors, type, easing; the drifting backdrop |

The clips, the music, `public/qr.png` and `props.local.json` (it holds our names) are not in Git: the
scripts make them again. Changing a scene's length means changing its clip's length in
`../tools/promo_clips.mjs` and in `render.mjs` too; `render.mjs` refuses to render when they disagree.
