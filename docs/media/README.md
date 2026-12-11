# Media for the repository front page

These files are shown by the top-level `README.md` and by GitHub's repository card. None of them is used by the site itself.

| File | What it is | Made from |
|---|---|---|
| `grow.gif` | Hero animation, 880 px wide, 10 fps | `video/public/clips/grow.mp4` |
| `network.gif`, `explain.gif`, `trace.gif`, `count.gif`, `cell.gif`, `whatif.gif` | Gallery animations, 760 px wide, 12 fps | the clip of the same name in `video/public/clips/` |
| `qr.png` | QR code for `https://siyuanj.github.io/BiochemistryOS/`, 740 px | npm `qrcode@1.5.4` |
| `social-preview.html` → `social-preview.png` | GitHub social preview card, 1280 × 640 | headless Chrome, with `social-shot.png` |
| `social-shot.png` | The picture in the card: growth step 3 at 1200 × 800 | `node tools/report_figures.mjs --set social` |

## Remaking the GIFs

The clips are recorded from the live page by `node tools/promo_clips.mjs` (see the film's notes in `video/`). They are not kept in Git. With the clips in place, run from the repository root:

```bash
C=video/public/clips
ffmpeg -y -loglevel error -i $C/grow.mp4 \
  -vf "fps=10,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
  docs/media/grow.gif
for n in network explain trace count cell whatif; do
  ffmpeg -y -loglevel error -i $C/$n.mp4 \
    -vf "fps=12,scale=760:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
    docs/media/$n.gif
done
```

Together the seven GIFs are about 10 MB (2026-12-11). Keep each one under GitHub's 10 MB limit for images in a README.

## Remaking the QR code

Install `qrcode@1.5.4` in a scratch folder (not in this repository), then:

```bash
node -e "require('qrcode').toFile('docs/media/qr.png', 'https://siyuanj.github.io/BiochemistryOS/', {errorCorrectionLevel: 'M', margin: 2, width: 740}, e => { if (e) throw e })"
```

Decode the result once with a phone or a QR reader before committing it.

## Remaking the social preview

Retake the picture first if the site has changed (`python3 tools/build.py` must have run), then render the card:

```bash
node tools/report_figures.mjs --set social
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars \
  --window-size=1280,640 --screenshot=docs/media/social-preview.png docs/media/social-preview.html
```

The counts in `social-preview.html` are typed in by hand: update them from `python3 tools/build.py --check` when the network grows. GitHub's API cannot set the social preview; upload the PNG under Settings → General → Social preview.
