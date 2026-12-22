#!/usr/bin/env node
// Background music for the opening film, synthesized here so that nothing is borrowed:
// a soft pad, a plucked arpeggio, a round bass, a very quiet kick and shaker, with a little
// echo and reverb. 100 BPM in 4/4, so one beat is 18 frames at 30 fps and one bar is 72: the
// film's scenes (src/Promo.tsx) start on bar or half-bar lines, and a bell marks each start.
//
// Usage: node make_bgm.mjs        # writes public/bgm.wav (44.1 kHz, stereo, 16 bit; not in Git)
//
// The film must also work with the sound off, so the music carries no information.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = resolve(fileURLToPath(import.meta.url), '..');
const SR = 44100;
const BEAT = 0.6; // seconds, 100 BPM
const BAR = 4 * BEAT;
const FILM_BARS = 27; // 64.8 s, the length of the film
const BARS = Math.ceil(FILM_BARS);
const TAIL = 0.2; // a little silence after the last frame
const N = Math.ceil((FILM_BARS * BAR + TAIL) * SR);
// Scene starts in bars (see src/Promo.tsx): each gets a bell.
const SCENE_BARS = [0, 2, 4.5, 7.5, 12.5, 15, 17, 20, 22, 25];
const PEAK = 0.30; // final peak level; quiet on purpose (about -24 LUFS)

const L = new Float32Array(N);
const R = new Float32Array(N);
const wetL = new Float32Array(N); // what goes through the reverb
const wetR = new Float32Array(N);
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);
let seed = 20261210;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

// Four-bar loop: Fmaj7, C(add9)/E, Am7, G6sus.
const CHORDS = [
  { pad: [53, 57, 60, 64], bass: 41 },
  { pad: [52, 55, 60, 62], bass: 40 },
  { pad: [57, 60, 64, 67], bass: 45 },
  { pad: [55, 60, 62, 64], bass: 43 },
];
const chordAt = (bar) => CHORDS[Math.floor(bar) % 4];

// One note into the dry and wet buses. `shape(t, f)` is the waveform, `env(t)` the envelope.
function note(start, dur, f, gain, pan, shape, env, wet = 0.3) {
  const i0 = Math.max(0, Math.floor(start * SR));
  const i1 = Math.min(N, Math.floor((start + dur) * SR));
  const gl = gain * Math.cos((pan + 1) * Math.PI / 4);
  const gr = gain * Math.sin((pan + 1) * Math.PI / 4);
  for (let i = i0; i < i1; i++) {
    const t = (i - i0) / SR;
    const v = shape(t, f) * env(t, dur);
    L[i] += v * gl; R[i] += v * gr;
    wetL[i] += v * gl * wet; wetR[i] += v * gr * wet;
  }
}
const TAU = 2 * Math.PI;
const padShape = (t, f) => (Math.sin(TAU * f * 0.997 * t) + Math.sin(TAU * f * 1.003 * t + 1.3)) * 0.5
  + 0.18 * Math.sin(TAU * 2 * f * t + 0.4) + 0.06 * Math.sin(TAU * 3 * f * t);
const padEnv = (t, d) => Math.min(1, t / 0.7) * Math.min(1, (d - t) / 1.1) * (0.9 + 0.1 * Math.sin(TAU * 0.35 * t));
const pluckShape = (t, f) => Math.sin(TAU * f * t) + 0.32 * Math.sin(TAU * 2 * f * t) * Math.exp(-t * 9) + 0.1 * Math.sin(TAU * 3 * f * t) * Math.exp(-t * 16);
const pluckEnv = (t) => Math.min(1, t / 0.004) * Math.exp(-t / 0.2);
const bellShape = (t, f) => Math.sin(TAU * f * t) + 0.4 * Math.sin(TAU * 2.01 * f * t) * Math.exp(-t * 3) + 0.15 * Math.sin(TAU * 3.98 * f * t) * Math.exp(-t * 6);
const bellEnv = (t) => Math.min(1, t / 0.006) * Math.exp(-t / 0.9);
const bassShape = (t, f) => Math.sin(TAU * f * t) + 0.35 * Math.sin(TAU * 2 * f * t) + 0.08 * Math.sin(TAU * 3 * f * t);
const bassEnv = (t, d) => Math.min(1, t / 0.03) * Math.min(1, (d - t) / 0.12) * (0.55 + 0.45 * Math.exp(-t / 0.5));

// Pad: the whole film; quieter under the full arrangement.
for (let bar = 0; bar < BARS; bar++) {
  const full = bar >= 2 && bar < 22;
  chordAt(bar).pad.forEach((m, k) => note(bar * BAR, BAR + 0.9, hz(m), full ? 0.05 : 0.065, (k - 1.5) * 0.35, padShape, padEnv, 0.5));
}
// Arpeggio: eighth notes over the chord an octave up, bars 2 to 24.5, softer under the glove
// scene (from bar 22) and silent for the last half bar before the snap.
const ARP = [0, 2, 1, 3, 2, 3, 1, 2];
for (let bar = 2; bar < 25; bar++) {
  const tones = chordAt(bar).pad.map((m) => m + 12);
  for (let e = 0; e < 8; e++) {
    if (bar + e / 8 >= 24.5) break;
    const m = tones[ARP[(e + (bar % 2) * 3) % 8]] + (e === 5 && bar % 4 === 3 ? 12 : 0);
    const vel = (e % 2 === 0 ? 0.075 : 0.05) * (0.85 + 0.3 * rnd()) * (bar >= 22 ? 0.75 : 1);
    note(bar * BAR + e * BEAT / 2, 1.2, hz(m), vel, e % 2 ? 0.45 : -0.45, pluckShape, pluckEnv, 0.45);
  }
}
// Bass: the root twice a bar, bars 2 to 24.5.
for (let bar = 2; bar < 25; bar++) {
  const f = hz(chordAt(bar).bass);
  note(bar * BAR, BEAT * 1.9, f, 0.11, 0, bassShape, bassEnv, 0.05);
  if (bar < 24) note(bar * BAR + 2 * BEAT, BEAT * 1.9, f, 0.09, 0, bassShape, bassEnv, 0.05);
}
// Kick (beats 1 and 3) and shaker (off-beats), bars 4 to 22, both far back in the mix.
for (let bar = 4; bar < 22; bar++) {
  for (const b of [0, 2]) {
    const i0 = Math.floor((bar * BAR + b * BEAT) * SR);
    let ph = 0;
    for (let i = 0; i < 0.3 * SR && i0 + i < N; i++) {
      const t = i / SR;
      ph += TAU * (46 + 70 * Math.exp(-t / 0.035)) / SR;
      const v = Math.sin(ph) * Math.exp(-t / 0.11) * 0.16;
      L[i0 + i] += v; R[i0 + i] += v;
    }
  }
  for (let e = 1; e < 8; e += 2) {
    const i0 = Math.floor((bar * BAR + e * BEAT / 2) * SR);
    let lp = 0; let prev = 0;
    for (let i = 0; i < 0.07 * SR && i0 + i < N; i++) {
      const x = rnd() * 2 - 1;
      lp += 0.5 * (x - lp);
      const hp = x - lp - prev * 0.2; prev = hp; // crude band emphasis: mostly highs
      const v = hp * Math.exp(-(i / SR) / 0.018) * 0.022;
      L[i0 + i] += v * 0.8; R[i0 + i] += v * 1.1;
    }
  }
}
// A bell at each scene start, and a few in the opening and closing bars.
SCENE_BARS.forEach((bar, k) => {
  const c = chordAt(bar).pad;
  note(bar * BAR, 3.2, hz(c[2] + 24), 0.06, k % 2 ? 0.3 : -0.3, bellShape, bellEnv, 0.7);
  note(bar * BAR, 3.2, hz(c[0] + 12), 0.035, 0, bellShape, bellEnv, 0.7);
});
for (const [bar, beat, deg] of [[0, 2, 3], [1, 0, 1], [1, 2.5, 2], [25, 2, 3], [26, 0, 2], [26, 2, 1]]) {
  note(bar * BAR + beat * BEAT, 3.0, hz(chordAt(bar).pad[deg] + 12), 0.05, deg % 2 ? 0.4 : -0.4, bellShape, bellEnv, 0.7);
}

// The glove scene (src/scenes/Gauntlet.tsx, from film frame 1584): a rising chime as each of
// the five gems lands (scene frames 117 + 9i, on the half beats), a chord when the kernel
// lights (171), a swell into the snap (198), the snap itself and a soft low thump under it.
const at = (sceneFrame) => (1584 + sceneFrame) / 30;
[77, 81, 84, 86, 89].forEach((m, i) => {
  note(at(117 + 9 * i), 2.4, hz(m), 0.05, -0.5 + 0.25 * i, bellShape, bellEnv, 0.6);
});
for (const m of [65, 69, 72, 79]) note(at(171), 3.0, hz(m), 0.032, (m - 70) / 20, bellShape, bellEnv, 0.7);
note(at(171), 1.6, hz(41), 0.08, 0, bassShape, bassEnv, 0.1);
{
  // The swell: a tone rising an octave and a breath of noise, both getting louder.
  const i0 = Math.floor(at(171) * SR);
  const i1 = Math.floor(at(198) * SR);
  let ph = 0; let lp = 0;
  for (let i = i0; i < i1; i++) {
    const u = (i - i0) / (i1 - i0);
    ph += TAU * (330 * 2 ** u) / SR;
    lp += 0.08 * ((rnd() * 2 - 1) - lp);
    const v = (Math.sin(ph) * 0.02 + lp * 0.05) * u * u;
    L[i] += v; R[i] += v; wetL[i] += v * 0.5; wetR[i] += v * 0.5;
  }
}
{
  // The snap: a very short crack of bright noise, then the thump.
  const i0 = Math.floor(at(198) * SR);
  let prev = 0;
  for (let i = 0; i < 0.03 * SR && i0 + i < N; i++) {
    const x = rnd() * 2 - 1;
    const hp = x - prev; prev = x;
    const v = hp * Math.exp(-(i / SR) / 0.004) * 0.22;
    L[i0 + i] += v; R[i0 + i] += v; wetL[i0 + i] += v * 0.8; wetR[i0 + i] += v * 0.8;
  }
  let ph = 0;
  for (let i = 0; i < 0.9 * SR && i0 + i < N; i++) {
    const t = i / SR;
    ph += TAU * (40 + 50 * Math.exp(-t / 0.06)) / SR;
    const v = Math.sin(ph) * Math.exp(-t / 0.28) * 0.14;
    L[i0 + i] += v; R[i0 + i] += v;
  }
}

// Echo on the wet bus (dotted eighth, ping-pong), then a small Schroeder reverb.
function echo(a, b, delay, fb) {
  const d = Math.floor(delay * SR);
  for (let i = d; i < N; i++) { a[i] += b[i - d] * fb; }
  for (let i = 2 * d; i < N; i++) { b[i] += a[i - d] * fb * 0.8; }
}
echo(wetL, wetR, BEAT * 0.75, 0.32);
function reverb(x, combs, allpasses) {
  const out = new Float32Array(N);
  for (const [len, g] of combs) {
    const buf = new Float32Array(len); let p = 0; let lp = 0;
    for (let i = 0; i < N; i++) {
      const y = buf[p];
      lp += 0.35 * (y - lp); // damping: the tail loses its highs
      buf[p] = x[i] + lp * g;
      out[i] += y * 0.25;
      p = (p + 1) % len;
    }
  }
  for (const [len, g] of allpasses) {
    const buf = new Float32Array(len); let p = 0;
    for (let i = 0; i < N; i++) {
      const b = buf[p]; const y = -g * out[i] + b;
      buf[p] = out[i] + g * y; out[i] = y; p = (p + 1) % len;
    }
  }
  return out;
}
const revL = reverb(wetL, [[1557, 0.84], [1617, 0.83], [1491, 0.85], [1422, 0.86]], [[225, 0.6], [556, 0.6]]);
const revR = reverb(wetR, [[1583, 0.84], [1641, 0.83], [1513, 0.85], [1447, 0.86]], [[241, 0.6], [579, 0.6]]);

// Mix, fade in and out, gentle saturation, then scale to the quiet target peak.
let peak = 0;
const end = FILM_BARS * BAR - 0.05; // silent by the last frame: the film ends there
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const fade = Math.min(1, t / 0.4) * Math.min(1, Math.max(0, (end - t) / 3.4)) ** 1.5;
  L[i] = Math.tanh((L[i] + revL[i] * 0.9) * 1.6) * fade;
  R[i] = Math.tanh((R[i] + revR[i] * 0.9) * 1.6) * fade;
  peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
}
const k = PEAK / peak;
const pcm = Buffer.alloc(44 + N * 4);
pcm.write('RIFF', 0); pcm.writeUInt32LE(36 + N * 4, 4); pcm.write('WAVEfmt ', 8);
pcm.writeUInt32LE(16, 16); pcm.writeUInt16LE(1, 20); pcm.writeUInt16LE(2, 22);
pcm.writeUInt32LE(SR, 24); pcm.writeUInt32LE(SR * 4, 28); pcm.writeUInt16LE(4, 32); pcm.writeUInt16LE(16, 34);
pcm.write('data', 36); pcm.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) {
  pcm.writeInt16LE(Math.round(L[i] * k * 32767), 44 + i * 4);
  pcm.writeInt16LE(Math.round(R[i] * k * 32767), 46 + i * 4);
}
mkdirSync(join(HERE, 'public'), { recursive: true });
writeFileSync(join(HERE, 'public', 'bgm.wav'), pcm);
console.log(`wrote public/bgm.wav (${(N / SR).toFixed(1)} s)`);
