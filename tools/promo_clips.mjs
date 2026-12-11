#!/usr/bin/env node
// Screen recordings of the web app for the opening film (video/): serves web/, drives the page
// in headless Chrome the way a visitor would (a drawn pointer moves and clicks, keys are
// pressed) and records the page with its own animations, frame by frame, into
// video/public/clips/<name>.mp4 (30 fps, 2560 x 1440) with <name>.json (length and marks).
// The clips are not in Git: this script makes them again, and makes the same clip every time.
//
// Usage:
//   python3 tools/build.py            # web/data.js must be current
//   node tools/promo_clips.mjs [--only grow,trace] [--chrome PATH]
//   node tools/promo_clips.mjs --probe 'mode=atlas&lang=en' 'JS expression'   # look at the page
//
// Needs Node 22+ (built-in WebSocket), Google Chrome and ffmpeg.
//
// How a clip is recorded. Chrome cannot take sharp pictures as fast as the page animates, so the
// page's clock is replaced (CLOCK below): performance.now, requestAnimationFrame, timers and CSS
// animations all follow a clock that this script moves forward one film frame at a time, taking
// a picture after each step. One second of the clip is therefore exactly one second of the
// page's time (or `speed` seconds), however long the pictures take, and each action lands on a
// chosen frame, which lets the film (video/src/Promo.tsx) cut to the beat of its music.
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, existsSync, writeFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, extname, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(import.meta.url), '..', '..');
const WEB = join(ROOT, 'web');
const OUT = join(ROOT, 'video', 'public', 'clips');
const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : dflt; };
const ONLY = opt('only', '').split(',').filter(Boolean);
const PROBE = args.includes('--probe') ? args.slice(args.indexOf('--probe') + 1) : null;
const CHROME = opt('chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const VIEW = { width: 1280, height: 720 };
const SCALE = 2; // 2560 x 1440 pictures: the film shows them 1440 wide
const FPS = 30;
const FRAME_MS = 1000 / FPS;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- The clips. Lengths are in film frames and must be the scene's length in
// video/src/Promo.tsx minus CLIP_AT (video/render.mjs checks this). `ui` is the visitor (makeUi).
// Things on the map are given as expressions evaluated in the page that return {x, y} on screen.
const mapPoint = (expr) => `(() => { const n = window.__network; const o = ${expr}; const b = document.querySelector('#canvas').getBoundingClientRect(); return { x: b.left + n.view.x + o.x * n.view.k, y: b.top + n.view.y + o.y * n.view.k }; })()`;
// A metabolite's circle: the first copy of the first of `biggs` that is on screen with nothing over it.
const nodePoint = (...biggs) => `(() => {
  const n = window.__network; const b = document.querySelector('#canvas').getBoundingClientRect();
  for (const bigg of ${JSON.stringify(biggs)}) {
    for (const d of n.model.nodes) {
      if (d.bigg !== bigg || d.el.classList.contains('hidden')) continue;
      const x = b.left + n.view.x + d.x * n.view.k; const y = b.top + n.view.y + d.y * n.view.k;
      if (x < 30 || y < 60 || x > innerWidth - 30 || y > innerHeight - 110) continue;
      const at = document.elementFromPoint(x, y);
      if (at && at.closest('#canvas')) return { x, y, bigg };
    }
  }
  return null;
})()`;
const rxnPoint = (id) => mapPoint(`(() => { const r = n.model.reactions.find((d) => d.id === ${JSON.stringify(id)}); return { x: r.lx, y: r.ly }; })()`);
// An element of a panel by the words it starts with (headings differ in tag from panel to panel).
const byText = (panel, words) => `[...document.querySelectorAll(${JSON.stringify(panel + ' *')})].find((el) => el.children.length === 0 && el.textContent.trim().startsWith(${JSON.stringify(words)}))`;
const CLIPS = [
  {
    // One network: the system starts, then two metabolites are clicked in turn and the map
    // keeps only what each connects to.
    name: 'network', hash: 'mode=atlas&lang=en', frames: 152, boot: true,
    // The Details window where a user has put it, over the Atlas window on the right (the app
    // remembers a window's place): on a screen this small its own place, the left side, is
    // over the very part of the map that a click on pyruvate lights up.
    wins: { inspect: { x: 868, y: 12, w: 400, h: 594 } },
    async run(ui) {
      await ui.until(64); // the boot screen runs and fades
      await ui.moveToPoint(nodePoint('pyr_c'), 16);
      await ui.click(); ui.mark('pyruvate');
      await ui.hold(30);
      await ui.moveToPoint(nodePoint('accoa_m', 'oaa_m', 'lac__L_c', 'ala__L_c'), 14);
      await ui.click(); ui.mark('neighbor');
    },
  },
  {
    // Every reaction, explained: PFK-1 is clicked, its Details window opens, is enlarged and
    // scrolled from the equation in structures to the regulation.
    name: 'explain', hash: 'mode=atlas&lang=en', frames: 188,
    prepare: "window.__network.winAction('atlas', 'min')",
    async run(ui) {
      await ui.hold(16);
      await ui.moveToPoint(rxnPoint('PFK'), 18);
      await ui.click(); ui.mark('open');
      await ui.hold(20);
      await ui.moveTo('#win-inspect .wc.max', 14);
      await ui.click(); ui.mark('max');
      await ui.hold(12);
      await ui.move(430, 330, 12);
      await ui.scrollTo('#win-inspect .panel', byText('#win-inspect .panel', 'Equation in structures'), 24);
      await ui.hold(26);
      await ui.scrollTo('#win-inspect .panel', byText('#win-inspect .panel', 'Where the atoms go'), 24);
    },
  },
  {
    // Grow: through all the steps with the Next button, slowly at first and then on every beat;
    // the page moves the camera to what each step adds.
    name: 'grow', hash: 'mode=build&stage=0&lang=en', frames: 332,
    async run(ui) {
      await ui.hold(6);
      await ui.moveTo('#stepper [data-step="1"]', 16);
      // The scene starts on a bar line and the clip CLIP_AT frames into it: these clicks are on beats.
      const clicks = [26, 62, 98, 134, 152, 170, 188, 206, 224, 242, 260, 278];
      for (let i = 0; i < clicks.length; i++) {
        await ui.until(clicks[i]);
        await ui.click(); ui.mark(`stage-${i + 1}`);
      }
    },
  },
  {
    // Trace: the labeled carbon of [1-14C]glucose spreads step by step; the camera follows it.
    name: 'trace', hash: 'mode=trace&preset=glc1&tstep=0&lang=en', frames: 152, speed: 1.5,
    async run(ui) {
      await ui.hold(8);
      await ui.moveTo('#stepper [data-tstep="1"]', 14);
      for (let i = 1; i <= 36; i++) {
        await ui.click(2); if (i % 6 === 1) ui.mark(`step-${i}`);
        await ui.hold(i < 8 ? 4 : 1);
      }
    },
  },
  {
    // Count: the Energy tab, then the complete oxidation of glucose; the page shows the route
    // and its ATP account.
    name: 'count', hash: 'mode=atlas&lang=en', frames: 116,
    async run(ui) {
      await ui.hold(12);
      await ui.moveTo('#win-atlas [data-tab="atlas:ledgers"]', 14);
      await ui.click(); ui.mark('tab');
      await ui.hold(2);
      // The list of routes is longer than the 720-pixel window: bring the route into view first.
      await ui.scrollTo('#win-atlas .panel', '#win-atlas [data-ledger="glucose_oxidation"]', 8);
      await ui.moveTo('#win-atlas [data-ledger="glucose_oxidation"]', 14);
      await ui.click(); ui.mark('ledger');
      await ui.hold(30);
      await ui.scrollTo('#win-atlas .panel', byText('#win-atlas .panel', 'Net equation'), 22);
    },
  },
  {
    // Inside the cell: from one cell type to the next, then into the hepatocyte's mitochondrion.
    name: 'cell', hash: 'mode=cell&cell=animal&lang=en', frames: 188,
    async run(ui) {
      await ui.hold(14);
      for (const id of ['myocyte', 'neuron', 'plant', 'hepatocyte']) {
        await ui.moveTo(`#win-cell [data-cell="${id}"]`, 10);
        await ui.click(); ui.mark(id);
        await ui.hold(16);
      }
      await ui.scrollTo('#win-cell .panel', '#win-cell [data-cell-region="0"]', 10);
      await ui.moveTo('#win-cell [data-cell-region="1"]', 12);
      await ui.click(); ui.mark('mitochondrion');
    },
  },
  {
    // What if: uncontrolled diabetes is chosen, then its first steps are walked through.
    name: 'whatif', hash: 'mode=case&lang=en', frames: 116,
    async run(ui) {
      await ui.hold(6);
      await ui.scrollTo('#win-case .panel', '#win-case [data-case="diabetes"]', 12);
      await ui.moveTo('#win-case [data-case="diabetes"]', 10);
      await ui.click(); ui.mark('case');
      await ui.hold(22);
      for (const i of [0, 1]) {
        await ui.scrollTo('#win-case .panel', `#win-case [data-casestep="${i}"]`, 8);
        await ui.moveTo(`#win-case [data-casestep="${i}"]`, 8);
        await ui.click(); ui.mark(`step-${i + 1}`);
        await ui.hold(12);
      }
    },
  },
];

// ---- The page's clock, replaced before any of the page's scripts run ----
// Until hold() is called the clock follows real time, so the page loads and settles as usual.
const CLOCK = `(() => {
  if (window.__clock) return;
  const realRaf = window.requestAnimationFrame.bind(window);
  const realNow = performance.now.bind(performance);
  let now = realNow();
  let manual = !!window.__promoHold;
  let seq = 0;
  const rafs = new Map();
  const timers = new Map();
  performance.now = () => now;
  window.requestAnimationFrame = (cb) => { const id = ++seq; rafs.set(id, cb); return id; };
  window.cancelAnimationFrame = (id) => { rafs.delete(id); };
  window.setTimeout = (cb, ms, ...a) => { const id = ++seq; timers.set(id, { at: now + Math.max(0, +ms || 0), run: () => cb(...a), every: 0 }); return id; };
  window.setInterval = (cb, ms, ...a) => { const id = ++seq; const every = Math.max(1, +ms || 0); timers.set(id, { at: now + every, run: () => cb(...a), every }); return id; };
  window.clearTimeout = window.clearInterval = (id) => { timers.delete(id); };
  // CSS animations: each is paused and placed by hand at the clock's time since it first appeared.
  const started = new WeakMap();
  const ended = new WeakSet();
  const animations = () => {
    for (const a of document.getAnimations()) {
      if (ended.has(a)) continue;
      if (!started.has(a)) started.set(a, now);
      const t = now - started.get(a);
      const end = a.effect ? a.effect.getComputedTiming().endTime : Infinity;
      try {
        if (a.playState !== 'paused') a.pause();
        if (Number.isFinite(end) && t >= end) { ended.add(a); a.finish(); } else a.currentTime = t;
      } catch (e) { /* an animation removed while we look at it */ }
    }
  };
  const step = (dt) => {
    now += dt;
    for (let guard = 0; guard < 5000; guard++) {
      let next = null; let nid = 0;
      for (const [id, tm] of timers) if (tm.at <= now && (!next || tm.at < next.at)) { next = tm; nid = id; }
      if (!next) break;
      if (next.every) next.at += next.every; else timers.delete(nid);
      try { next.run(); } catch (e) { console.error(e); }
    }
    const cbs = [...rafs.values()];
    rafs.clear();
    for (const cb of cbs) { try { cb(now); } catch (e) { console.error(e); } }
    animations();
  };
  let last = realNow();
  const follow = () => { if (manual) return; const t = realNow(); step(t - last); last = t; realRaf(follow); };
  realRaf(follow);
  window.__clock = {
    hold: () => { manual = true; },
    step,
    // Two real frames: what the step changed has been drawn before the picture is taken.
    drawn: () => new Promise((done) => realRaf(() => realRaf(() => done(true)))),
  };
})()`;

// The pointer drawn into the page (headless Chrome shows none): an arrow that glides to where
// the real mouse events are sent, and dips when it clicks. It runs on the page's clock.
const POINTER = `(() => {
  if (window.__pointer) return;
  const el = document.createElement('div');
  el.style.cssText = 'position:fixed;left:0;top:0;width:24px;height:34px;z-index:2147483647;pointer-events:none;transform-origin:2px 2px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))';
  el.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="34" viewBox="0 0 24 34"><path d="M2 2 L2 26.5 L8 20.9 L12.2 30.8 L16 29.2 L11.9 19.5 L20.2 19.5 Z" fill="#111" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/></svg>';
  document.documentElement.appendChild(el);
  const p = { x: 700, y: 470, s: 1 };
  const draw = () => { el.style.transform = 'translate(' + (p.x - 2) + 'px,' + (p.y - 2) + 'px) scale(' + p.s + ')'; };
  draw();
  window.__pointer = {
    pos: () => ({ x: p.x, y: p.y }),
    move: (x, y, ms) => {
      const x0 = p.x, y0 = p.y, t0 = performance.now();
      const tick = (t) => {
        const u = Math.min(1, (t - t0) / Math.max(1, ms));
        const e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
        p.x = x0 + (x - x0) * e; p.y = y0 + (y - y0) * e; draw();
        if (u < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    },
    press: () => { p.s = 0.84; draw(); setTimeout(() => { p.s = 1; draw(); }, 100); },
  };
})()`;

// ---- Web server for web/ ----
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png' };
function serve() {
  const srv = createServer((req, res) => {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '');
    const file = join(WEB, path || 'index.html');
    if (!file.startsWith(WEB + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(readFileSync(file));
  });
  return new Promise((r) => srv.listen(0, '127.0.0.1', () => r(srv)));
}

if (!existsSync(join(WEB, 'data.js'))) {
  console.error('web/data.js is missing: run python3 tools/build.py first');
  process.exit(1);
}
const clips = CLIPS.filter((c) => !ONLY.length || ONLY.includes(c.name));
if (!PROBE && !clips.length) { console.error(`no clip named ${ONLY.join(', ')}; there are: ${CLIPS.map((c) => c.name).join(', ')}`); process.exit(1); }
const srv = await serve();
const base = `http://127.0.0.1:${srv.address().port}/index.html`;
const dir = mkdtempSync(join(tmpdir(), 'promo-chrome-'));
const proc = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`,
  '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
let failed = false;
try {
  const portFile = join(dir, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const [port, wsPath] = readFileSync(portFile, 'utf8').trim().split('\n');
  const ws = new WebSocket(`ws://127.0.0.1:${port}${wsPath}`);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const pending = new Map();
  ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
  const send = (method, params = {}, sessionId) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });
  const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' });
  const { result: { sessionId } } = await send('Target.attachToTarget', { targetId, flatten: true });
  const cdp = (m, p) => send(m, p, sessionId);
  const evaluate = async (expr) => {
    const r = await cdp('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.result.exceptionDetails) throw new Error(`in the page, ${expr.slice(0, 160)}: ${JSON.stringify(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text)}`);
    return r.result.result.value;
  };
  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { ...VIEW, deviceScaleFactor: SCALE, mobile: false });
  // Light theme; motion is left on, unlike in tools/report_figures.mjs: the motion is the point.
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }, { name: 'prefers-reduced-motion', value: 'no-preference' }] });

  // Loads a view. With `boot` the clock is held from the first moment and the boot screen, which
  // the page shows once per session, is still to come; otherwise the page is left to settle.
  let pre = null;
  // `wins`: window places as the app remembers them once a user has moved a window
  // (localStorage 'mn-wins'); set afresh for every view, so one clip's places never reach the next.
  const open = async (hash, boot, wins) => {
    if (pre) await cdp('Page.removeScriptToEvaluateOnNewDocument', { identifier: pre });
    const places = wins ? `localStorage.setItem('mn-wins', ${JSON.stringify(JSON.stringify(wins))})` : "localStorage.removeItem('mn-wins')";
    const flags = `window.__promoHold = ${boot ? 'true' : 'false'}; try { ${boot ? "sessionStorage.removeItem('mn-booted')" : "sessionStorage.setItem('mn-booted', '1')"}; ${places}; } catch (e) {}`;
    pre = (await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `${flags}\n${CLOCK}` })).result.identifier;
    await cdp('Page.navigate', { url: 'about:blank' });
    await sleep(200);
    await cdp('Page.navigate', { url: `${base}#${hash}` });
    await sleep(400);
    let ready = false;
    for (let i = 0; i < 150 && !ready; i++) {
      ready = await evaluate(boot ? '!!window.__network' : "!!window.__network && document.getElementById('boot').hidden");
      if (!ready) await sleep(100);
    }
    if (!ready) throw new Error(`${hash}: the page did not finish loading`);
    if (!boot) {
      await sleep(1300);
      await evaluate("document.querySelectorAll('.toast').forEach((t) => t.remove());");
    }
  };

  if (PROBE) {
    await open(PROBE[0], false);
    console.log(JSON.stringify(await evaluate(PROBE[1]), null, 1));
  }
  mkdirSync(OUT, { recursive: true });
  for (const clip of PROBE ? [] : clips) {
    const began = Date.now();
    await open(clip.hash, clip.boot, clip.wins);
    if (clip.prepare) { await evaluate(clip.prepare); await sleep(700); }
    await evaluate(POINTER);
    await evaluate('window.__clock.hold()');
    const tmp = mkdtempSync(join(tmpdir(), `promo-${clip.name}-`));
    const marks = [];
    let frame = 0;
    const dt = FRAME_MS * (clip.speed || 1);
    // One film frame: the clock moves, the page draws, the picture is taken.
    const shoot = async (before) => {
      if (before) await evaluate(before);
      await evaluate(`window.__clock.step(${dt})`);
      if (clip.boot) await evaluate("document.querySelectorAll('.toast').forEach((t) => t.remove());");
      await evaluate('window.__clock.drawn()');
      const shot = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
      writeFileSync(join(tmp, `f${String(frame).padStart(6, '0')}.jpg`), Buffer.from(shot.result.data, 'base64'));
      frame += 1;
    };
    const ui = makeUi({ cdp, evaluate, shoot, dt, frameNo: () => frame, mark: (label) => marks.push({ label, frame }) });
    await clip.run(ui);
    if (frame > clip.frames) throw new Error(`${clip.name}: its actions take ${frame} frames, more than its ${clip.frames}`);
    await ui.until(clip.frames);
    const mp4 = join(OUT, `${clip.name}.mp4`);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(tmp, 'f%06d.jpg'),
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '13', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4]);
    writeFileSync(join(OUT, `${clip.name}.json`), JSON.stringify({ frames: frame, fps: FPS, speed: clip.speed || 1, marks }, null, 1) + '\n');
    rmSync(tmp, { recursive: true, force: true });
    console.log(`wrote ${mp4.slice(ROOT.length + 1)}: ${frame} frames (${(frame / FPS).toFixed(1)} s) in ${((Date.now() - began) / 1000).toFixed(0)} s`);
  }
  ws.close();
} catch (e) {
  failed = true;
  console.error(e.message || e);
} finally {
  proc.kill();
  srv.close();
  await sleep(500);
  try { rmSync(dir, { recursive: true, force: true }); } catch { /* Chrome may still hold files */ }
}
process.exit(failed ? 1 : 0);

// The visitor: a pointer and a keyboard on the page. Time passes only in shoot(), one film
// frame at a time, so every method that takes time takes it in frames.
function makeUi({ cdp, evaluate, shoot, dt, frameNo, mark }) {
  const mouse = (type, x, y, extra = {}) => cdp('Input.dispatchMouseEvent', { type, x, y, button: 'none', ...extra });
  const pos = () => evaluate('window.__pointer.pos()');
  const ease = (u) => (u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2);
  const ui = {
    eval: evaluate,
    mark,
    async hold(frames) { for (let i = 0; i < frames; i++) await shoot(); },
    // Holds until the clip is at `frame`; an action that should land there is called next.
    async until(frame) {
      if (frameNo() > frame) throw new Error(`frame ${frame} has passed: the clip is already at ${frameNo()}`);
      await ui.hold(frame - frameNo());
    },
    // Glides to a point in `frames`; the real mouse follows so that hover effects show.
    async move(x, y, frames = 14) {
      const from = await pos();
      await evaluate(`window.__pointer.move(${x}, ${y}, ${frames * dt})`);
      for (let i = 1; i <= frames; i++) {
        await shoot();
        if (i % 3 === 0 || i === frames) await mouse('mouseMoved', from.x + (x - from.x) * (i / frames), from.y + (y - from.y) * (i / frames));
      }
    },
    // Glides to the middle of an element, given as a CSS selector.
    async moveTo(selector, frames = 14) {
      const r = await evaluate(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el) return null; const b = el.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; })()`);
      if (!r) throw new Error(`nothing on the page for ${selector}`);
      await ui.move(r.x, r.y, frames);
    },
    // Glides to a point given by an expression evaluated in the page.
    async moveToPoint(expr, frames = 14) {
      const r = await evaluate(expr);
      if (!r) throw new Error('none of the map items asked for can be clicked: off screen or under a window');
      await ui.move(r.x, r.y, frames);
    },
    // Presses and releases where the pointer is; takes `frames` (the dip shows in them).
    async click(frames = 3) {
      const { x, y } = await pos();
      await evaluate('window.__pointer.press()');
      await mouse('mousePressed', x, y, { button: 'left', buttons: 1, clickCount: 1 });
      await mouse('mouseReleased', x, y, { button: 'left', buttons: 0, clickCount: 1 });
      await ui.hold(frames);
    },
    async key(key, code = key, keyCode = 0) {
      await cdp('Input.dispatchKeyEvent', { type: 'keyDown', key, code, windowsVirtualKeyCode: keyCode });
      await cdp('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode: keyCode });
    },
    // Scrolls a panel so that an element inside it comes near its top, eased over `frames`.
    // Both are expressions or selectors; the scroll position is set frame by frame, because
    // Chrome animates wheel scrolling on its own clock.
    async scrollTo(panel, target, frames = 24) {
      const q = (s) => (s.includes('(') ? s : `document.querySelector(${JSON.stringify(s)})`);
      const r = await evaluate(`(() => { const p = ${q(panel)}; const el = ${q(target)}; if (!p || !el) return null; const max = p.scrollHeight - p.clientHeight; return { from: p.scrollTop, to: Math.max(0, Math.min(max, p.scrollTop + el.getBoundingClientRect().top - p.getBoundingClientRect().top - 16)) }; })()`);
      if (!r) throw new Error(`nothing on the page for ${panel} or ${target}`);
      for (let i = 1; i <= frames; i++) {
        await shoot(`${q(panel)}.scrollTop = ${r.from + (r.to - r.from) * ease(i / frames)}`);
      }
    },
  };
  return ui;
}
