#!/usr/bin/env node
// Renders the opening film: dist/video/BiochemistryOS-promo.mp4 (with the quiet music) and
// BiochemistryOS-promo-silent.mp4 (the same pictures, no sound track).
//
// Usage (from video/, after `npm install`):
//   python3 ../tools/build.py          # web/data.js must be current
//   node ../tools/promo_clips.mjs      # records public/clips/*.mp4 from the web app
//   node render.mjs
//
// The counts and the members' names are read from the project (tools/facts.mjs) and passed
// to the film as props, written to props.local.json (not in Git: it holds the names).
import { execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ROOT, buildStats, memberNames, stageNeeds } from '../tools/facts.mjs';

const HERE = resolve(fileURLToPath(import.meta.url), '..');
const OUT_DIR = join(ROOT, 'dist', 'video');
// Each feature's clip and its length in frames: the scene's length in src/Promo.tsx minus the
// 28 frames (CLIP_AT in src/Feature.tsx) before the clip starts.
const CLIPS = { network: 152, explain: 188, grow: 332, trace: 152, count: 116, cell: 188, whatif: 116 };

for (const [name, frames] of Object.entries(CLIPS)) {
  const meta = join(HERE, 'public', 'clips', `${name}.json`);
  if (!existsSync(meta) || !existsSync(join(HERE, 'public', 'clips', `${name}.mp4`))) {
    throw new Error(`public/clips/${name}.mp4 is missing: run node ../tools/promo_clips.mjs`);
  }
  const got = JSON.parse(readFileSync(meta, 'utf8')).frames;
  if (got !== frames) throw new Error(`clip ${name} is ${got} frames long, its scene needs ${frames}: record it again or change the scene`);
}
// The music is made again every time (a second or two), so it always has the film's length.
execFileSync('node', ['make_bgm.mjs'], { cwd: HERE, stdio: 'inherit' });
// The QR code on the last card is the project's own (docs/media/README.md says how it is made).
copyFileSync(join(ROOT, 'docs', 'media', 'qr.png'), join(HERE, 'public', 'qr.png'));

const stats = buildStats();
const props = {
  music: true,
  modules: stats.modules,
  reactions: stats.reactions,
  metabolites: stats.metabolites,
  cases: stats.cases,
  cellTypes: stats.cellTypes,
  names: Object.values(memberNames()),
  needs: stageNeeds(),
};
writeFileSync(join(HERE, 'props.local.json'), JSON.stringify(props, null, 1) + '\n');
mkdirSync(OUT_DIR, { recursive: true });
const film = join(OUT_DIR, 'BiochemistryOS-promo.mp4');
const silent = join(OUT_DIR, 'BiochemistryOS-promo-silent.mp4');
execFileSync('npx', ['remotion', 'render', 'Promo', film, '--props=props.local.json', '--codec=h264', '--crf=16', '--jpeg-quality=95'],
  { cwd: HERE, stdio: 'inherit' });
// The silent copy has the very same pictures: only the sound track is left out.
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', film, '-an', '-c:v', 'copy', '-movflags', '+faststart', silent]);
console.log(`wrote ${film.slice(ROOT.length + 1)} and ${silent.slice(ROOT.length + 1)}`);
